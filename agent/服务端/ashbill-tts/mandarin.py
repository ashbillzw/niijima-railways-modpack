"""Optional GakuNavi test-zh front end, scoped to one CUDA worker."""
from pathlib import Path
import re
import sys
import unicodedata


class Mandarin:
    def __init__(self, cfg, speech):
        root = Path(cfg['zhRoot'])
        sys.path.insert(0, str(root / 'deps'))
        from transformers import BertModel, BertTokenizer
        import cn2an
        from pypinyin import Style, lazy_pinyin

        self.s = speech
        self.convert = cn2an.transform
        self.pinyin = lambda text: lazy_pinyin(text, style=Style.TONE3,
                                               neutral_tone_with_five=True, tone_sandhi=True)
        mapping = Path(cfg['voiceRoot']) / 'GPT-SoVITS/GPT_SoVITS/text/opencpop-strict.txt'
        self.table = dict(line.split('\t', 1) for line in mapping.read_text('utf8').splitlines() if line.strip())
        self.tokenizer = BertTokenizer(vocab_file=str(root / 'bert/vocab.txt'))
        self.model = speech.ready(BertModel.from_pretrained(
            str(root / 'bert'), local_files_only=True, weights_only=True, add_pooling_layer=False))

    def normalize(self, text):
        text = unicodedata.normalize('NFKC', text)
        text = self.convert(text, 'an2cn')
        text = text.translate(str.maketrans('、:;.', ',,,。', '“”‘’「」《》'))
        text = re.sub(r'[ \t]+', '', text)
        if re.search(r'[^\u3400-\u9fff,。!?\r\n]', text):
            raise ValueError('unsupported Mandarin character')
        return text

    def encode(self, text):
        text = text.replace('。', '.')
        seq = self.pinyin(text)
        for match in re.finditer('全长', text):
            seq[match.start()+1] = 'chang2'
        phones, counts = [], []
        for x in seq:
            if x in (',', '.', '!', '?'):
                phones.append(x)
                counts.append(1)
            else:
                if not re.fullmatch('[a-z]+[1-5]', x):
                    raise ValueError('pinyin')
                onset, final = self.table[x[:-1]].split()
                phones.extend([onset, final+x[-1]])
                counts.append(2)
        ids = self.s.cleaned_text_to_sequence(phones, 'v2')
        tokens = self.tokenizer(text, return_tensors='pt').to(self.s.DEV)
        h = self.model(**tokens, output_hidden_states=True).hidden_states[-3][0, 1:-1]
        if len(h) != len(counts):
            raise ValueError('Mandarin token alignment')
        repeats = self.s.torch.tensor(counts, device=self.s.DEV)
        return ids, h.repeat_interleave(repeats, dim=0, output_size=len(ids))
