"""Single-utterance FP16 semantic decoder. Use the existing transformer, not a second model."""
import torch
from AR.models.utils import sample


class GraphDecoder:
    # Right-aligned cache, one free position for the next token. Never evict real history.
    def __init__(self, speech, width=512):
        self.s = speech
        self.g = g = speech.gpt
        self.width = width
        self.pos = torch.zeros(1, device='cuda', dtype=torch.long)
        self.token = torch.zeros((1, 1), device='cuda', dtype=torch.long)
        self.mask = torch.zeros(width, device='cuda', dtype=torch.bool)
        self.cache = torch.zeros((2*g.num_layers, 1, width-1, g.model_dim),
                                 device='cuda', dtype=speech.DT)
        self.pe = g.ar_audio_position.pe[:, :width].to(self.cache)
        stream = torch.cuda.Stream()
        stream.wait_stream(torch.cuda.current_stream())
        with torch.cuda.stream(stream):
            for _ in range(3):
                self._step()
        torch.cuda.current_stream().wait_stream(stream)
        self.graph = torch.cuda.CUDAGraph()
        with torch.cuda.graph(self.graph, stream=stream):
            self.logits = self._step()

    def _step(self):
        g = self.g
        p = g.ar_audio_position
        x = g.ar_audio_embedding(self.token)*p.x_scale + p.alpha*self.pe.index_select(1,self.pos)
        keys, vals = self.cache.chunk(2)
        x, k, v = g.t2s_transformer.decode_next_token(x, list(keys.unbind()), list(vals.unbind()), self.mask)
        for buf, new in zip(self.cache.unbind(), k+v):
            buf.copy_(new[:,1:])
        return g.ar_predict_layer(x[:, -1])

    def start(self, ids, features=None):
        s, g = self.s, self.g
        phones = torch.tensor([s.prompt_ids + ids], device='cuda')
        x = g.ar_text_embedding(phones) + g.bert_proj.bias
        if features is not None:
            # The Japanese reference retains its zero BERT input.
            x[:,len(s.prompt_ids):] += torch.nn.functional.linear(features, g.bert_proj.weight)
        x = g.ar_text_position(x)
        y = g.ar_audio_position(g.ar_audio_embedding(s.prompt))
        xy = torch.cat([x,y], dim=1)
        size = xy.shape[1]
        if size >= self.width-12:
            raise ValueError('prompt too long')
        i = torch.arange(size, device='cuda')
        mask = (i[None,:] >= x.shape[1]) & (i[None,:] > i[:,None])
        out,k,v = g.t2s_transformer.process_prompt(xy, mask, None)
        self.cache.zero_()
        self.cache[:,:, -size:].copy_(torch.stack(k+v))
        self.mask.fill_(True)
        self.mask[-size-1:] = False
        self.size = size
        self.pos.fill_(y.size(1))
        return g.ar_predict_layer(out[:, -1]), k, v

    def advance(self, tok):
        self.token.copy_(tok)
        self.mask[-self.size-1] = False
        self.graph.replay()
        self.size += 1
        self.pos.add_(1)
        return self.logits

    def render(self, ids, seed, features=None):
        s = self.s
        torch.manual_seed(seed)
        scores, _, _ = self.start(ids, features)
        history = s.prompt
        for n in range(min(300, self.width-self.size)):
            if n < 11:
                scores = scores[:, :-1]
            tok = sample(scores, history, top_k=15, top_p=1.0, temperature=1.0, repetition_penalty=1.35)[0]
            if n >= 11 and ((scores.argmax() == self.g.EOS) | (tok == self.g.EOS)).item():
                break
            history = torch.cat((history, tok), dim=1)
            scores = self.advance(tok)
        else:
            raise ValueError('segment too long')
        return s.vocoder.decode(history[:, -n:].unsqueeze(0), torch.tensor([ids],device='cuda'),
                                [s.spec],speed=1.0,sv_emb=[s.speaker])[0,0].float().cpu().numpy()
