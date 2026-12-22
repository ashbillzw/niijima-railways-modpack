// Headless renderer for rectangular mesh faces with per-corner pixel UVs.
// The reference space is X right, Y up, Z away. Input normals are outward.
using System;
using System.IO;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace StagePreview {
public sealed class MeshInput {
    public string atlas {get;set;}
    public FaceInput[] quads {get;set;}
}
public sealed class FaceInput {
    public int? box {get;set;}
    public float[][] p {get;set;}
    public float[][] uv {get;set;}
    public float[] n {get;set;}
}
struct Vec {
    public float x,y,z;
    public Vec(double a,double b,double c) { x=(float)a; y=(float)b; z=(float)c; }
    public Vec(float[] a) { x=a[0]; y=a[1]; z=a[2]; }
    public static Vec operator +(Vec a,Vec b) {return new Vec(a.x+b.x,a.y+b.y,a.z+b.z);}
    public static Vec operator -(Vec a,Vec b) {return new Vec(a.x-b.x,a.y-b.y,a.z-b.z);}
    public static Vec operator *(Vec a,double f) {return new Vec(a.x*f,a.y*f,a.z*f);}
    public static float Dot(Vec a,Vec b) {return a.x*b.x+a.y*b.y+a.z*b.z;}
    public static Vec Cross(Vec a,Vec b) {return new Vec(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
    public Vec Unit() {return this*(1.0/Math.Sqrt(Math.Max(1e-12,Dot(this,this))));}
}
struct Face {
    public Vec p,deltaA,deltaB,n;
    public float u,v,ua,ub,va,vb,thickness;
    public Face(FaceInput f) {
        thickness=float.MaxValue;
        p=new Vec(f.p[0]);
        deltaA=new Vec(f.p[1])-p;
        deltaB=new Vec(f.p[3])-p;
        n=new Vec(f.n).Unit();
        u=f.uv[0][0]; v=f.uv[0][1];
        ua=f.uv[1][0]-u; va=f.uv[1][1]-v;
        ub=f.uv[3][0]-u; vb=f.uv[3][1]-v;
    }
}
struct Basis {
    public Vec right,up,view;
    public Basis(double yaw,double pitch) {
        double a=yaw*Math.PI/180, p=pitch*Math.PI/180;
        right=new Vec(Math.Cos(a),0,-Math.Sin(a));
        up=new Vec(Math.Sin(a)*Math.Sin(p),Math.Cos(p),Math.Cos(a)*Math.Sin(p));
        view=new Vec(-Math.Sin(a)*Math.Cos(p),Math.Sin(p),-Math.Cos(a)*Math.Cos(p));
    }
    public Basis(Vec f) {
        view=f.Unit();
        right=Vec.Cross(view,Math.Abs(view.y)>.98f ? new Vec(1,0,0) : new Vec(0,1,0)).Unit();
        up=Vec.Cross(right,view).Unit();
    }
}
sealed class Frame {
    public int w,h;
    public Basis basis;
    public float scale,dx,dy,focusPixels,eyeDepth;
    public Vec eye;
    public int[] color,id;
    public float[] depth;
    public Frame(int width,int height,bool visible) {
        w=width; h=height; id=new int[w*h]; depth=new float[w*h];
        if(visible)color=new int[w*h];
    }
    public void Init(Basis b,Vec center,double span,double focal=0) {
        basis=b;
        scale=(float)(h/span);
        dx=w*.5f-Vec.Dot(center,b.right)*scale;
        dy=h*.5f+Vec.Dot(center,b.up)*scale;
        // Focal is specified in mm on a 36 mm vertical frame. Changing
        // focal length retains Span at the subject, as in a dolly zoom.
        focusPixels=(float)(focal*h/36.0);
        eye=center+b.view*(focusPixels/scale);
        eyeDepth=Vec.Dot(eye,b.view);
        for(int i=0;i<depth.Length;i++)depth[i]=-1e7f;
    }
    public float ScreenX(Vec p) {
        return focusPixels==0 ? dx+Vec.Dot(p,basis.right)*scale :
          w*.5f+Vec.Dot(p-eye,basis.right)*focusPixels/(eyeDepth-Vec.Dot(p,basis.view));
    }
    public float ScreenY(Vec p) {
        return focusPixels==0 ? dy-Vec.Dot(p,basis.up)*scale :
          h*.5f-Vec.Dot(p-eye,basis.up)*focusPixels/(eyeDepth-Vec.Dot(p,basis.view));
    }
    public Vec Position(double ix,double iy,float depth) {
        if(focusPixels==0)
            return basis.right*((ix-dx)/scale)+basis.up*((dy-iy)/scale)+basis.view*depth;
        double k=(eyeDepth-depth)/focusPixels;
        return eye+basis.right*((ix-w*.5)*k)+basis.up*((h*.5-iy)*k)+basis.view*(depth-eyeDepth);
    }
    public void Fit(Basis b,Face[] faces) {
        float x0=1e7f,y0=1e7f,x1=-1e7f,y1=-1e7f;
        foreach(Face f in faces){
            float x=Vec.Dot(f.p,b.right), xa=Vec.Dot(f.deltaA,b.right), xb=Vec.Dot(f.deltaB,b.right);
            float y=Vec.Dot(f.p,b.up), ya=Vec.Dot(f.deltaA,b.up), yb=Vec.Dot(f.deltaB,b.up);
            x0=Math.Min(x0,x+Math.Min(0,xa)+Math.Min(0,xb));
            x1=Math.Max(x1,x+Math.Max(0,xa)+Math.Max(0,xb));
            y0=Math.Min(y0,y+Math.Min(0,ya)+Math.Min(0,yb));
            y1=Math.Max(y1,y+Math.Max(0,ya)+Math.Max(0,yb));
        }
        Vec center=b.right*((x0+x1)*.5)+b.up*((y0+y1)*.5);
        Init(b,center,Math.Max(x1-x0,y1-y0)*1.015+.05);
    }
    // Project each parallelogram and solve its 2D affine inverse at every sample.
    // Pixel centers never sample the far edge of their atlas rectangle.
    public void Raster(Face[] faces,int[] atlas,int tw,int th) {
        if(focusPixels>0) {RasterPinhole(faces,atlas,tw,th);return;}
        for(int index=0;index<faces.Length;index++) {
            Face f=faces[index];
            if(Vec.Dot(f.n,basis.view)<=0.000001f)continue;
            float x=dx+Vec.Dot(f.p,basis.right)*scale;
            float y=dy-Vec.Dot(f.p,basis.up)*scale;
            float z=Vec.Dot(f.p,basis.view);
            float xa=Vec.Dot(f.deltaA,basis.right)*scale;
            float ya=-Vec.Dot(f.deltaA,basis.up)*scale;
            float za=Vec.Dot(f.deltaA,basis.view);
            float xb=Vec.Dot(f.deltaB,basis.right)*scale;
            float yb=-Vec.Dot(f.deltaB,basis.up)*scale;
            float zb=Vec.Dot(f.deltaB,basis.view);
            float det=xa*yb-xb*ya;
            if(Math.Abs(det)<.000002f) continue;
            int x0=Math.Max(0,(int)(x+Math.Min(0,xa)+Math.Min(0,xb)));
            int x1=Math.Min(w-1,(int)(x+Math.Max(0,xa)+Math.Max(0,xb)));
            int y0=Math.Max(0,(int)(y+Math.Min(0,ya)+Math.Min(0,yb)));
            int y1=Math.Min(h-1,(int)(y+Math.Max(0,ya)+Math.Max(0,yb)));
            float ax=yb/det,ay=-xb/det,bx=-ya/det,by=xa/det;
            for(int iy=y0;iy<=y1;iy++){
                float a0=(iy+.5f-y)*ay,b0=(iy+.5f-y)*by;
                int row=iy*w;
                for(int ix=x0;ix<=x1;ix++){
                    float rx=ix+.5f-x;
                    float a=rx*ax+a0, b=rx*bx+b0;
                    if(a<-.00001f||a>1.00001f||b<-.00001f||b>1.00001f)continue;
                    int k=row+ix;
                    float d=z+za*a+zb*b;
                    if(d<depth[k]+.000001f)continue;
                    float ai=Math.Max(.0001f,Math.Min(.9999f,a));
                    float bi=Math.Max(.0001f,Math.Min(.9999f,b));
                    int u=Math.Max(0,Math.Min(tw-1,(int)(f.u+f.ua*ai+f.ub*bi)));
                    int v=Math.Max(0,Math.Min(th-1,(int)(f.v+f.va*ai+f.vb*bi)));
                    int rgba=atlas[v*tw+u];
                    if(rgba>=0)continue;
                    depth[k]=d; id[k]=index;
                    if(color!=null)color[k]=rgba;
                }
            }
        }
    }
    // Intersect the ray at each sample with the actual face basis. This
    // yields perspective-correct depth and u/v without a diagonal seam.
    void RasterPinhole(Face[] faces,int[] atlas,int tw,int th) {
        Vec du=basis.right*(1.0/focusPixels),dv=basis.up*(-1.0/focusPixels);
        for(int index=0;index<faces.Length;index++) {
            Face f=faces[index];
            Vec delta=f.p-eye;
            if(Vec.Dot(f.n,delta)>=-1e-6f)continue;
            Vec cross=Vec.Cross(f.deltaA,f.deltaB);
            float det=Vec.Dot(cross,delta);
            if(Math.Abs(det)<1e-9f)continue;
            Vec wd=cross*(1.0/det);
            Vec wa=Vec.Cross(f.deltaB,delta)*(1.0/det);
            Vec wb=Vec.Cross(delta,f.deltaA)*(1.0/det);
            float l=w,t=h,r=0,b=0;
            int behind=0;
            for(int j=0;j<4;j++){
                Vec corner=f.p;
                if((j&1)!=0)corner+=f.deltaA;
                if((j&2)!=0)corner+=f.deltaB;
                if(Vec.Dot(corner,basis.view)>eyeDepth-.00001f){behind++;continue;}
                float x=ScreenX(corner),y=ScreenY(corner);
                l=Math.Min(l,x);r=Math.Max(r,x);t=Math.Min(t,y);b=Math.Max(b,y);
            }
            if(behind==4)continue;
            if(behind!=0){l=t=0;r=w;b=h;}
            int xmin=(int)Math.Max(0,l),xmax=(int)Math.Min(w-1,r);
            int ymin=(int)Math.Max(0,t),ymax=(int)Math.Min(h-1,b);
            if(xmin>xmax||ymin>ymax)continue;
            float dx0=Vec.Dot(wd,du),dxa=Vec.Dot(wa,du),dxb=Vec.Dot(wb,du);
            Vec baseRay=du*(xmin+.5-w*.5)-basis.view;
            for(int iy=ymin;iy<=ymax;iy++) {
                Vec ray=baseRay+dv*(iy+.5-h*.5);
                float y0=Vec.Dot(wd,ray),ya=Vec.Dot(wa,ray),yb=Vec.Dot(wb,ray);
                int row=iy*w;
                for(int ix=xmin;ix<=xmax;ix++) {
                    float local=ix-xmin;
                    float d=y0+dx0*local, a=ya+dxa*local, s=yb+dxb*local;
                    if(d<=0||a<-.00001f*d||a>1.00001f*d||s<-.00001f*d||s>1.00001f*d)continue;
                    float distance=1/d;
                    float z=eyeDepth-distance;
                    int k=row+ix;
                    if(z<depth[k]+.000001f)continue;
                    float ai=Math.Max(.0001f,Math.Min(.9999f,a*distance));
                    float bi=Math.Max(.0001f,Math.Min(.9999f,s*distance));
                    int u=Math.Max(0,Math.Min(tw-1,(int)(f.u+f.ua*ai+f.ub*bi)));
                    int v=Math.Max(0,Math.Min(th-1,(int)(f.v+f.va*ai+f.vb*bi)));
                    int rgba=atlas[v*tw+u];
                    if(rgba>=0)continue;
                    depth[k]=z; id[k]=index; color[k]=rgba;
                }
            }
        }
    }
}
struct Sample {
    public int index,face,cell,count;
    public Vec point;
}
// Per-pixel bins hold a separate lighting probe for every visible face.
// One subpixel hitting a narrow side wall must not shade the entire pixel.
sealed class ProbeMap {
    public int[] start;
    public Sample[] samples;
    public ProbeMap(Frame m,int ss) {
        int w=m.w/ss,h=m.h/ss;
        start=new int[w*h+1];
        var points=new List<Sample>(w*h/3);
        var cells=new Sample[ss*ss];
        var distance=new int[ss*ss];
        for(int y=0;y<h;y++)for(int x=0;x<w;x++) {
            int n=0,pixel=y*w+x;
            start[pixel]=points.Count;
            for(int sy=0;sy<ss;sy++)for(int sx=0;sx<ss;sx++) {
                int q=(y*ss+sy)*m.w+x*ss+sx;
                if(m.depth[q]<-1e6f)continue;
                int face=m.id[q],k=0;
                while(k<n&&cells[k].face!=face)++k;
                if(k==n) {
                    cells[k]=new Sample{index=pixel,face=face};
                    distance[k]=int.MaxValue;
                    n++;
                }
                int dx=2*sx-ss+1,dy=2*sy-ss+1,r2=dx*dx+dy*dy;
                cells[k].count++;
                if(r2<=distance[k]){cells[k].cell=q;distance[k]=r2;}
            }
            for(int k=0;k<n;k++) {
                int q=cells[k].cell;
                cells[k].point=m.Position(q%m.w+.5,q/m.w+.5,m.depth[q]);
                points.Add(cells[k]);
            }
        }
        start[w*h]=points.Count;
        samples=points.ToArray();
    }
}
struct Visibility {
    public float shadow,weight,contact;
    public Vec returned;
}
struct Exposure {
    public float shade,contact;
    public Vec returned;
}
struct Light {
    public float r,g,b,shine,west,east,north,south;
    public float nx,ny,nv;
    public Vec corner,axisU,axisV;
    public float sizeU,sizeV,thickness;
    public float EdgeRoll(Vec point) {
        Vec relative=point-corner;
        float u=Vec.Dot(relative,axisU);
        float v=Vec.Dot(relative,axisV);
        float gap=Math.Min(Math.Min(u,sizeU-u),Math.Min(v,sizeV-v));
        float width=Math.Min(.057f,.155f*Math.Min(thickness,Math.Min(sizeU,sizeV)));
        float x=Math.Max(0,Math.Min(1,1-gap/Math.Max(.00001f,width)));
        return x*x*(1.85f-.85f*x);
    }
}
// Reconstruct each pixel by a compact tent over the supersample grid.
// Workers own three rows each, so a neighbor never sees a partial exposure.
sealed class Film {
    struct Tap {
        public float center,horizontal,vertical,diagonal;
        public int step,row;
    }
    private readonly int w,h,ss;
    private readonly Vec[] bands;
    private readonly Tap[] filter;
    public Film(int width,int height,int sampling) {
        w=width; h=height; ss=sampling;
        bands=new Vec[3*w*h];
        filter=new Tap[ss*ss];
        for(int j=0;j<ss;j++)for(int i=0;i<ss;i++){
            float x=(i+.5f)/ss-.5f, y=(j+.5f)/ss-.5f;
            float u=Math.Abs(x),v=Math.Abs(y);
            filter[j*ss+i]=new Tap{step=x<0?-1:1,row=y<0?-w:w,
                center=(1-u)*(1-v),horizontal=u*(1-v),vertical=(1-u)*v,diagonal=u*v};
        }
    }
    // Partly linearize the texture response while integrating. The inverse
    // below preserves solid texels exactly and avoids a heavy dark outline.
    private static float Energy(double c) {
        return (float)(c*(.55+.45*c/255));
    }
    private static float Display(float energy) {
        return (float)(2*energy/(.55+Math.Sqrt(.3025+1.8*energy/255)));
    }
    public void Deposit(int x,int y,int i,int j,double r,double g,double b){
        Tap tap=filter[j*ss+i];
        int offset=x+tap.step;
        int side=offset<0||offset>=w?0:tap.step;
        int line=((y==0&&tap.row<0)||(y==h-1&&tap.row>0))?0:tap.row;
        int slot=w*(3*y+1)+x;
        float a=Energy(r),d=Energy(g),e=Energy(b);
        Accumulate(slot,tap.center,a,d,e);
        Accumulate(slot+side,tap.horizontal,a,d,e);
        Accumulate(slot+line,tap.vertical,a,d,e);
        Accumulate(slot+side+line,tap.diagonal,a,d,e);
    }
    private void Accumulate(int slot,float weight,float a,float d,float e) {
        bands[slot].x+=a*weight;
        bands[slot].y+=d*weight;
        bands[slot].z+=e*weight;
    }
    public Vec Read(int x,int y) {
        int k=w*(3*y+1)+x;
        Vec rgb=bands[k];
        if(y>0)rgb+=bands[k-2*w];
        if(y<h-1)rgb+=bands[k+2*w];
        rgb*=1.0/(ss*ss);
        return new Vec(Display(rgb.x),Display(rgb.y),Display(rgb.z));
    }
}
public sealed class Studio {
    private int tw,th;
    private int[] atlas;
    private Face[] faces;
    private Vec feet;
    private float lowY;
    private Studio(string path) {
        JavaScriptSerializer reader=new JavaScriptSerializer();
        reader.MaxJsonLength=128*1024*1024;
        var m=reader.Deserialize<MeshInput>(File.ReadAllText(path));
        if(m.quads==null||m.quads.Length==0)throw new ArgumentException("Empty scene");
        string texture=Path.Combine(Path.GetDirectoryName(path),m.atlas);
        using(Bitmap bm=new Bitmap(texture)){
            tw=bm.Width; th=bm.Height; atlas=new int[tw*th];
            var data=bm.LockBits(new Rectangle(0,0,tw,th),ImageLockMode.ReadOnly,PixelFormat.Format32bppArgb);
            for(int y=0;y<th;y++)Marshal.Copy(IntPtr.Add(data.Scan0,y*data.Stride),atlas,y*tw,tw);
            bm.UnlockBits(data);
        }
        faces=Array.ConvertAll(m.quads,q=>new Face(q));
        // Cuboid thickness governs the effective radius of a rolled edge.
        // A painted overlay or very thin sheet must not shine like a solid block.
        var byBox=new Dictionary<int,List<int>>();
        for(int i=0;i<faces.Length;i++){
            int? id=m.quads[i].box;
            if(!id.HasValue)continue;
            List<int> group;
            if(!byBox.TryGetValue(id.Value,out group))
                byBox[id.Value]=group=new List<int>(6);
            group.Add(i);
        }
        foreach(var group in byBox.Values){
            if(group.Count!=6)continue;
            foreach(int i in group)foreach(int j in group) {
                if(Vec.Dot(faces[i].n,faces[j].n)>-.9999f)continue;
                float width=Math.Abs(Vec.Dot(faces[i].p-faces[j].p,faces[i].n));
                if(width>1e-5f)faces[i].thickness=width;
            }
        }
        lowY=float.MaxValue;
        foreach(var f in faces)lowY=Math.Min(lowY,f.p.y+Math.Min(0,f.deltaA.y)+Math.Min(0,f.deltaB.y));
        int nFeet=0; feet=new Vec();
        foreach(var f in faces)if(f.p.y<lowY+.75f){feet+=f.p+f.deltaA*.5+f.deltaB*.5;nFeet++;}
        if(nFeet!=0)feet=feet*(1.0/nFeet);
        feet.y=lowY;
    }

    // Diffuse occlusion from actual geometry, sampled over a golden-angle sphere.
    // Light buffers are private to each worker, so views are reproducible.
    private Exposure[] Occlusion(Frame main,ProbeMap probes,int ss,int count,Vec key) {
        int w=main.w/ss,h=main.h/ss;
        var pts=probes.samples;
        Exposure[] amount=new Exposure[pts.Length];
        if(count==0)return amount;
        int workers=Math.Min(Math.Min(8,Environment.ProcessorCount),count);
        int dim=count<=24?384:count<96?640:896;
        var partial=new Visibility[workers][];
        Parallel.For(0,workers,worker=>{
            Frame shadow=new Frame(dim,dim,true);
            var values=new Visibility[pts.Length];
            for(int s=worker;s<count;s+=workers){
                double a=(s+.5)*2.39996322972865;
                double t=1-2*(s+.5)/count,rad=Math.Sqrt(1-t*t);
                Vec dir=new Vec(rad*Math.Cos(a),t,rad*Math.Sin(a));
                shadow.Fit(new Basis(dir),faces);
                shadow.Raster(faces,atlas,tw,th);
                float keyDot=Math.Max(0,Vec.Dot(key,dir));
                float radiance=.47f+.22f*dir.y+4.45f*keyDot*keyDot*keyDot*keyDot;
                var b=shadow.basis;
                for(int j=0;j<pts.Length;j++) {
                    int id=pts[j].face;
                    Vec normal=faces[id].n;
                    float cosN=Vec.Dot(normal,dir);
                    if(cosN<=.025f)continue;
                    float weight=cosN*radiance;
                    values[j].weight+=weight;
                    Vec p=pts[j].point;
                    float x=shadow.dx+Vec.Dot(p,b.right)*shadow.scale;
                    float y=shadow.dy-Vec.Dot(p,b.up)*shadow.scale;
                    int ix=(int)x,iy=(int)y;
                    if(ix<0||iy<0||ix>=dim||iy>=dim)continue;
                    int pindex=iy*dim+ix;
                    if(shadow.id[pindex]==id) continue;
                    float depth=Vec.Dot(p,dir);
                    // Compare to the receiver plane at the probe's actual sample center.
                    float correction=((ix+.5f-x)*Vec.Dot(b.right,normal)-
                        (iy+.5f-y)*Vec.Dot(b.up,normal))/(shadow.scale*cosN);
                    float dist=shadow.depth[pindex]-depth+correction;
                    if(dist>.014f){
                        float extinction=weight*(.43f+.57f/(1+dist*.44f));
                        float contact=weight/(1+dist*2.25f);
                        values[j].shadow+=extinction;
                        values[j].contact+=contact;
                        // One diffuse return. The nearest visible blocker supplies a
                        // bounded ambient tint, never a second copy of direct light.
                        int rgba=shadow.color[pindex];
                        float scatter=contact/255f;
                        values[j].returned.x+=scatter*((rgba>>16)&255);
                        values[j].returned.y+=scatter*((rgba>>8)&255);
                        values[j].returned.z+=scatter*(rgba&255);
                    }
                }
            }
            partial[worker]=values;
        });
        for(int j=0;j<pts.Length;j++){
            float weight=0,blocked=0,proximity=0;
            Vec scatter=new Vec();
            for(int b=0;b<workers;b++){
                var probe=partial[b][j]; weight+=probe.weight; blocked+=probe.shadow;
                proximity+=probe.contact; scatter+=probe.returned;
            }
            if(weight>.0001f)amount[j]=new Exposure {
                shade=blocked/weight, contact=proximity/weight, returned=scatter*(1f/weight)
            };
        }
        // Local bilateral integration suppresses low-sample speckle inside each face.
        Exposure[] smooth=new Exposure[pts.Length];
        Parallel.For(0,pts.Length,j=>{
            int k=pts[j].index,x=k%w,y=k/w,id=pts[j].face;
            float sum=0,near=0,wt=0;
            Vec returned=new Vec();
            for(int b=Math.Max(0,y-2);b<=Math.Min(y+2,h-1);b++)
              for(int a=Math.Max(0,x-2);a<=Math.Min(x+2,w-1);a++){
                int pixel=b*w+a;
                for(int pi=probes.start[pixel];pi<probes.start[pixel+1];pi++){
                    if(pts[pi].face!=id)continue;
                    float v=(3-Math.Abs(a-x))*(3-Math.Abs(b-y))*pts[pi].count;
                    Exposure e=amount[pi];
                    wt+=v;sum+=v*e.shade;near+=v*e.contact;returned+=e.returned*v;
                    break;
                }
              }
            smooth[j]=wt>0?new Exposure{shade=sum/wt,contact=near/wt,returned=returned*(1f/wt)}:amount[j];
        });
        return smooth;
    }

    private static int Channel(double v) {return v<0?0:v>255?255:(int)(v+.5);}
    // Soft roll-off keeps pearl and satin highlights below hard white.
    private static double Shoulder(double value) {
        return value<245 ? value : 255-10*Math.Exp((245-value)/10);
    }
    private static int Color(double r,double g,double b){
        return (255<<24)|(Channel(r)<<16)|(Channel(g)<<8)|Channel(b);
    }
    // Estimate a micro-bevel only at convex geometric breaks. Changes to
    // painted texels, coplanar seams and concave folds do not cause a glint.
    private float Edge(Frame m,int p,int step,float tangent,int count) {
        int id=m.id[p];
        float w=0;
        for(int q=1;q<=count;++q) {
            int b=p+step*q;
            if(m.id[b]==id&&m.depth[b]>-1e6f)continue;
            float d=(m.depth[p]-m.depth[b])*m.scale+tangent*q;
            if(d>.1f){
                w=Math.Min(1,(d-.1f)*1.5f);
                if(m.depth[b]>-1e6f&&d<.047f*m.scale+.45f*q){
                    // Suppress the spurious seam between nearly tangent facets.
                    float turn=1-Vec.Dot(faces[id].n,faces[m.id[b]].n);
                    w*=Math.Max(0,Math.Min(1,2.3f*turn));
                }
            }
            break;
        }
        return w;
    }
    private static float Pow16(float a) {
        a=Math.Max(0,a);a*=a;a*=a;a*=a;return a*a;
    }
    private static float EdgeLight(Vec n,Vec dir,Vec key,Vec fill,Vec rim,Vec eye) {
        // Integrate three samples across a rounded corner. The highlights
        // reflect the same soft sources as the faces on either side.
        Vec tangent=(dir-n*Vec.Dot(dir,n)).Unit();
        Vec k=(key+eye).Unit(),f=(fill+eye).Unit(),r=(rim+eye).Unit();
        double v=0;
        for(int i=0;i<3;i++){
            Vec e=(n+tangent*(.29+i*.42)).Unit();
            float gloss=35*Pow16(Vec.Dot(e,k))+18*Pow16(Vec.Dot(e,f))+22*Pow16(Vec.Dot(e,r));
            float diffuse=22*Math.Max(0,Vec.Dot(e,key)-Vec.Dot(n,key));
            v+=gloss+diffuse;
        }
        return (float)(v/3);
    }
    private static Vec Local(Vec x,Basis frame) {
        return new Vec(Vec.Dot(x,frame.right),Vec.Dot(x,frame.up),Vec.Dot(x,frame.view));
    }
    private static Light Lamp(Face face,Vec key,Vec fill,Vec rim,Basis basis) {
        Vec n=face.n;
        Vec eye=basis.view;
        float nk=Math.Max(0,Vec.Dot(n,key));
        float nf=Math.Max(0,Vec.Dot(n,fill));
        float nr=Math.Max(0,Vec.Dot(n,rim));
        float nv=Math.Max(0,Vec.Dot(n,eye));
        float sky=Math.Max(0,n.y);
        float baseValue=.535f+.25f*nk+.207f*nf+.154f*nv+.127f*sky+.091f*nr;
        float glint=Pow16(Vec.Dot(n,(eye+key).Unit()));
        return new Light{
            r=baseValue+.028f*nk+.021f*nr,
            g=baseValue+.01f*nf,
            b=baseValue+.011f*nf+.031f*sky+.029f*nr-.024f*nk,
            shine=.85f+glint*6.5f+nr*nr*5.4f+sky*8.0f,
            west=EdgeLight(n,basis.right*(-1),key,fill,rim,eye),
            east=EdgeLight(n,basis.right,key,fill,rim,eye),
            north=EdgeLight(n,basis.up,key,fill,rim,eye),
            south=EdgeLight(n,basis.up*(-1),key,fill,rim,eye),
            nx=Vec.Dot(n,basis.right),ny=Vec.Dot(n,basis.up),nv=Vec.Dot(n,eye),
            corner=Local(face.p,basis),axisU=Local(face.deltaA.Unit(),basis),
            axisV=Local(face.deltaB.Unit(),basis),
            thickness=face.thickness,
            sizeU=(float)Math.Sqrt(Vec.Dot(face.deltaA,face.deltaA)),
            sizeV=(float)Math.Sqrt(Vec.Dot(face.deltaB,face.deltaB))
        };
    }
    // Finite studio softboxes. The two axes have different lengths so that
    // satin, hair and the edges of the shoes reflect a narrow vertical card.
    private static float Softbox(Light lamp,float x,float y,float z,float vx,float vy) {
        float inv=(float)(1/Math.Sqrt(x*x+y*y+z*z+1e-5f));
        float hx=x*inv+vx,hy=y*inv+vy,hz=z*inv+1;
        float h=(hx*lamp.nx+hy*lamp.ny+hz*lamp.nv);
        if(h<0)return 0;
        float lobe=h*h/(hx*hx+hy*hy+hz*hz+.00001f);
        return Pow16(Math.Min(1,lobe));
    }
    // Diffuse card in view space. Finite source size regulates the near-field gain.
    private static float DiffuseCard(Light lamp,float x,float y,float z,float radius) {
        float d=x*x+y*y+z*z;
        float cos=Math.Max(0, (x*lamp.nx+y*lamp.ny+z*lamp.nv)/(float)Math.Sqrt(d+.0001f));
        return cos*radius/(radius+d);
    }
    // Reflect a rectangular strip light, in camera space, from actual facet
    // normals. The soft border models a frosted diffuser in front of the lamp.
    private static float Strip(float x,float y,float z,float rx,float ry,float rz,float side,
                               float y0,float z0,float halfHeight,float halfWidth) {
        float denom=side>0?rx:-rx;
        if(denom<.06f)return 0;
        float dist=(side-x)/rx;
        if(dist<=0)return 0;
        float Y=(y+dist*ry-y0)/halfHeight;
        float Z=(z+dist*rz-z0)/halfWidth;
        float shape=1+Y*Y*Y*Y+Z*Z*Z*Z;
        return 1/shape;
    }
    struct LightValue {
        public float r,g,b,shine;
        public LightValue Blend(LightValue other, float bias){
            return new LightValue{r=r+(other.r-r)*bias,g=g+(other.g-g)*bias,
                b=b+(other.b-b)*bias,shine=shine+(other.shine-shine)*bias};
        }
    }
    private static LightValue Irradiance(Light li,Exposure ex,Basis view,
                     float vx,float vy,float sx,float sy,float sz,float material,float satin) {
        float ao=ex.shade, near=ex.contact;
        float facing=Math.Max(.075f,li.nv+li.nx*vx+li.ny*vy);
        float panel=Softbox(li,-14-sx,43*view.up.y-sy,23+43*view.view.y-sz,vx,vy);
        float strip=Softbox(li,18-sx,.76f*(30*view.up.y-sy),12+30*view.view.y-sz,vx,vy);
        float rimPanel=Softbox(li,-13-sx,.80f*(34*view.up.y-sy),-8+34*view.view.y-sz,vx,vy);
        float grazing=Math.Max(0,1-facing);
        float rx=2*li.nx*facing-vx,ry=2*li.ny*facing-vy,rz=2*li.nv*facing-1;
        float cards=Strip(sx,sy,sz,rx,ry,rz,14,36*view.up.y,14+36*view.view.y,3.8f,8)
          +.90f*Strip(sx,sy,sz,rx,ry,rz,-15,33*view.up.y,1+33*view.view.y,7,12)
          +.75f*Strip(sx,sy,sz,rx,ry,rz,15,16*view.up.y,13+16*view.view.y,4,10);
        float gloss=(8.5f*panel+6.5f*strip+7*rimPanel+5.5f*grazing*grazing+13*cards)*satin;
        float gleam=(li.shine+gloss)*(1-ao*.90f);
        float occluded=1-(.565f-.166f*material)*ao-.31f*near;
        float wrap=1-material*.039f*li.nx;
        float local=DiffuseCard(li,9-sx,39*view.up.y-sy,16+39*view.view.y-sz,420f)
          +.7f*DiffuseCard(li,-12-sx,21*view.up.y-sy,15+21*view.view.y-sz,390f);
        float diffuse=occluded*(.982f+.062f*local+.00041f*(sy-20))*wrap;
        float bounce=.602f*material;
        float scatter=material*ao;
        float redLight=(li.r*(1-bounce)+1.055f*bounce)*diffuse*(1+.082f*scatter)+.265f*ex.returned.x;
        float greenLight=(li.g*(1-bounce)+1.026f*bounce)*diffuse*(1-.015f*ao)+.254f*ex.returned.y;
        float blueLight=(li.b*(1-bounce)+1.047f*bounce)*diffuse*(1-.003f*ao-.020f*scatter)+.243f*ex.returned.z;
        return new LightValue{r=redLight,g=greenLight,b=blueLight,shine=gleam};
    }

    // Skin diffuses incoming light over a small surface neighborhood. Only
    // coefficients of the incident field are integrated, never painted albedo.
    // Depth, facing and the local tangent plane reject unrelated geometry.
    private LightValue[] Diffusion(Frame main,ProbeMap probes,int ss,Basis view,Light[] lamps,Exposure[] occ) {
        int w=main.w/ss,h=main.h/ss;
        var pts=probes.samples;
        var input=new LightValue[pts.Length];
        var temp=new LightValue[pts.Length];
        List<int> indices=new List<int>();
        for(int i=0;i<pts.Length;i++){
            int k=pts[i].cell,ix=k%main.w,iy=k/main.w;
            int rgba=main.color[k],red=(rgba>>16)&255,green=(rgba>>8)&255,blue=rgba&255;
            if(red<167||red-blue<19||red-green<7)continue;
            indices.Add(i);
            Vec q=Local(pts[i].point,view);
            float vx=main.focusPixels>0 ? (main.w*.5f-ix-.5f)/main.focusPixels : 0;
            float vy=main.focusPixels>0 ? (iy+.5f-main.h*.5f)/main.focusPixels : 0;
            input[i]=Irradiance(lamps[pts[i].face],occ[i],view,vx,vy,q.x,q.y,q.z,1,.36f);
        }
        float unitsPerPixel=ss/main.scale;
        float sigma=Math.Min(24f,Math.Max(.5f,.204f/unitsPerPixel));
        int range=(int)Math.Ceiling(2.5f*sigma);
        float[] weight=new float[range+1];
        for(int d=0;d<=range;d++)weight[d]=(float)Math.Exp(-.5*d*d/(sigma*sigma));
        for(int pass=0;pass<2;pass++){
            int stride=pass==0?1:w;
            int length=pass==0?w:h;
            bool vertical=pass>0;
            Parallel.ForEach(indices,i=>{
                int p=pts[i].index,x=p%w,y=p/w,at=vertical?y:x;
                var origin=pts[i].point;
                Vec normal=faces[pts[i].face].n;
                LightValue mean=new LightValue();
                float sum=0;
                for(int d=-Math.Min(range,at);d<=Math.Min(range,length-at-1);d++){
                    int pixel=p+d*stride;
                    for(int j=probes.start[pixel];j<probes.start[pixel+1];j++){
                        LightValue val=input[j];
                        if(val.r<=0)continue;
                        float alignment=Vec.Dot(normal,faces[pts[j].face].n);
                        Vec delta=pts[j].point-origin;
                        float z=Vec.Dot(delta,view.view);
                        if(Math.Abs(z)>1.25f)continue;
                        // Across a very small fold, scattered light also reaches
                        // a subpixel side wall. Keep wider discontinuities sharp.
                        if(alignment<.78f){
                            if(alignment<-.35f||Vec.Dot(delta,delta)>.005625f)continue;
                            alignment=.88f;
                        }else{
                            float residual=Vec.Dot(delta,normal);
                            if(Math.Abs(residual)>.032f+Math.Abs(d*unitsPerPixel)*.48f)continue;
                        }
                        float g=weight[Math.Abs(d)]*alignment*alignment*pts[j].count/(1+z*z*6);
                        sum+=g;
                        mean.r+=g*val.r;mean.g+=g*val.g;mean.b+=g*val.b;mean.shine+=g*val.shine;
                    }
                }
                if(sum>0){
                    mean.r/=sum;mean.g/=sum;mean.b/=sum;mean.shine/=sum;
                    temp[i]=mean;
                }else temp[i]=input[i];
            });
            var swap=input;input=temp;temp=swap;
        }
        return input;
    }
    private void Render(int[] output,int xoff,int stride,double yaw,double pitch,
                        int w,int h,int ss,int samples,Vec center,double span,double focal) {
        Basis view=new Basis(yaw,pitch);
        Frame main=new Frame(w*ss,h*ss,true);
        main.Init(view,center,span,focal);
        main.Raster(faces,atlas,tw,th);
        // LGT_Key_Main, LGT_Fill_Soft, LGT_Rim_Back
        Vec key=(view.right*(-.32)+view.up*.94+view.view*1.16).Unit();
        Vec fill=(view.right*.96+view.up*.30+view.view*.66).Unit();
        Vec rim=(view.right*(-.85)+view.up*.40-view.view*.29).Unit();
        var light=Array.ConvertAll(faces,f=>Lamp(f,key,fill,rim,view));
        var probes=new ProbeMap(main,ss);
        Exposure[] occ=Occlusion(main,probes,ss,samples,key);
        var skinLight=Diffusion(main,probes,ss,view,light,occ);
        double mx=main.ScreenX(feet)/ss;
        double my=main.ScreenY(feet)/ss;
        float[,] footprint=new float[2,2];int[] num=new int[2];
        foreach(Face f in faces) {
            Vec c=f.p+f.deltaA*.5+f.deltaB*.5;
            if(c.y>lowY+.46f)continue;
            int j=c.x<feet.x?0:1;num[j]++;
            c.y=lowY;
            footprint[j,0]+=(main.ScreenX(c)-main.ScreenX(feet))/main.scale;
            footprint[j,1]+=(main.ScreenY(c)-main.ScreenY(feet))/main.scale;
        }
        for(int j=0;j<2;j++)if(num[j]!=0){
            footprint[j,0]/=num[j];footprint[j,1]/=num[j];
        }
        Film film=new Film(w,h,ss);
        int radius=Math.Max(1,Math.Min(5*ss,(int)Math.Ceiling(main.scale*.068f)));
        float centerZ=Vec.Dot(center,view.view);
        float centerX=Vec.Dot(center,view.right);
        float centerY=Vec.Dot(center,view.up);
        float invFocus=main.focusPixels>0?main.scale/main.focusPixels:0;
        Parallel.For(0,h,y=>{
            double dy=(y+.5-my)*span/h;
            for(int x=0;x<w;x++) {
                double dx=(x+.5-mx)*span/h;
                double vignette=((x+.5)/w-.5)*((x+.5)/w-.5)+((y+.5)/h-.5)*((y+.5)/h-.5);
                double ambient=1.6-3.75*vignette;
                if(dy>-3&&dy<3&&Math.Abs(dx)<15&&lowY<3){
                    double shade=.105*Math.Exp(-(dx+.8)*(dx+.8)/30-(dy+.22)*(dy+.22)/.86)
                                 +.127*Math.Exp(-dx*dx/13-(dy+.07)*(dy+.07)/.31);
                    for(int foot=0;foot<2;foot++) {
                        double fx=dx-footprint[foot,0],fy=dy-footprint[foot,1];
                        shade+=.32*Math.Exp(-fx*fx/2.0-fy*fy/.090);
                    }
                    ambient-=Math.Min(.55,shade)*213;
                }
                int lo=probes.start[y*w+x];
                float px=(x+.5f-w*.5f)*ss/main.scale;
                float py=(h*.5f-y-.5f)*ss/main.scale;
                float vx=-px*invFocus,vy=-py*invFocus;

                for(int iy=0;iy<ss;iy++) {
                    int start=(y*ss+iy)*main.w+x*ss;
                    for(int ix=0;ix<ss;ix++) {
                        int p=start+ix;
                        if(main.depth[p]<-1e6f){
                            film.Deposit(x,y,ix,iy,248+ambient,247+ambient,243+ambient);
                            continue;
                        }
                        int id=main.id[p],pi=lo;
                        while(probes.samples[pi].face!=id)++pi;
                        Exposure ex=occ[pi];
                        float ao=ex.shade;
                        var skin=skinLight[pi];
                        Light li=light[id];
                        int argb=main.color[p];
                        float red=(argb>>16)&255, green=(argb>>8)&255, blue=argb&255;
                        float facing=Math.Max(.075f,li.nv+li.nx*vx+li.ny*vy);
                        float ratio=1-(main.depth[p]-centerZ)*invFocus;
                        float slopeX=li.nx*ratio/facing;
                        float slopeY=li.ny*ratio/facing;
                        float border=0;
                        if(y*ss>=radius)border+=li.north*Edge(main,p,-main.w,-slopeY,radius);
                        if((w-x-1)*ss>=radius)border+=li.east*Edge(main,p,1,-slopeX,radius);
                        if(x*ss>=radius)border+=li.west*Edge(main,p,-1,slopeX,radius);
                        if((h-y-1)*ss>=radius)border+=li.south*Edge(main,p,main.w,slopeY,radius);
                        float sx=(px+(ix+.5f-.5f*ss)/main.scale)*ratio+centerX;
                        float sy=(py-(iy+.5f-.5f*ss)/main.scale)*ratio+centerY;
                        float sz=main.depth[p];
                        if(border>0)border*=li.EdgeRoll(new Vec(sx,sy,sz))*Math.Min(1,li.thickness*13f);
                        float material=Math.Max(0,Math.Min(1,(red-blue)/38f))*Math.Min(1,red/180);
                        float satin=1-.0029f*green;
                        LightValue v=Irradiance(li,ex,view,vx,vy,sx,sy,sz,material,satin);
                        if(skin.r>0&&material>.5f)v=v.Blend(skin,.973f*material*material);
                        // Printed ink and catchlights have a satin sheen. The
                        // near-white paint scatters more than the dark pigments.
                        float ink=li.thickness<.025f?1f:0;
                        float white=ink*Math.Max(0,Math.Min(1,(Math.Min(red,blue)-203f)/40));
                        float lit=white*.56f;
                        float redLight=v.r+(1.018f-v.r)*lit;
                        float greenLight=v.g+(1.012f-v.g)*lit;
                        float blueLight=v.b+(1.006f-v.b)*lit;
                        float gleam=v.shine*(1-.54f*ink)+Math.Min(35,border)*(1.14f+.4f*material)*(1-ao*.90f);
                        film.Deposit(x,y,ix,iy,Shoulder(red*redLight+gleam),
                            Shoulder(green*greenLight+gleam),Shoulder(blue*blueLight+gleam*1.060f));
                    }
                }
            }
        });
        Parallel.For(0,h,y=>{
            for(int x=0;x<w;x++) {
                Vec pixel=film.Read(x,y);
                output[y*stride+xoff+x]=Color(pixel.x,pixel.y,pixel.z);
            }
        });
    }
    public static void Draw(string model,string output,double[] yaws,double pitch,
        int w,int h,int ss,int samples,double cx,double cy,double cz,double span) {
        Draw(model,output,yaws,pitch,w,h,ss,samples,cx,cy,cz,span,0);
    }
    public static void Draw(string model,string output,double[] yaws,double pitch,
        int w,int h,int ss,int samples,double cx,double cy,double cz,double span,double focal) {
        if(w<16||h<16||w>8192||h>8192||yaws.Length<1||ss<1||ss>4||span<=0)
            throw new ArgumentException("Invalid camera parameters");
        if(focal<0 || focal>1000)throw new ArgumentException("Focal must be in the range 0..1000 mm.");
        var sw=Stopwatch.StartNew();
        Studio s=new Studio(model);
        int totalWidth=w*yaws.Length;
        int[] image=new int[totalWidth*h];
        int index=0;
        foreach(double yaw in yaws){
            s.Render(image,index*w,totalWidth,yaw,pitch,w,h,ss,samples,new Vec(cx,cy,cz),span,focal);
            index++;
        }
        using(Bitmap bm=new Bitmap(totalWidth,h,PixelFormat.Format32bppArgb)) {
            var rect=new Rectangle(0,0,totalWidth,h);
            var buf=bm.LockBits(rect,ImageLockMode.WriteOnly,PixelFormat.Format32bppArgb);
            for(int y=0;y<h;y++)Marshal.Copy(image,y*totalWidth,IntPtr.Add(buf.Scan0,buf.Stride*y),totalWidth);
            bm.UnlockBits(buf);
            bm.Save(output,ImageFormat.Png);
        }
        Console.WriteLine("{0} quads, {1}x{2}, {3} SS, {4} light samples, {5:F2}s. {6}",
            s.faces.Length,totalWidth,h,ss,samples,sw.Elapsed.TotalSeconds,output);
    }
}
}
