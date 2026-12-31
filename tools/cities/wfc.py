"""Wave function collapse for facades: python3 wfc.py → public/assets/env/cities/facades.bin

Every style is one 64 x 64 map of facade modules, solved on a torus, so walls of any size can cut a piece out of it.
A cell of the map = one window axis x one floor. The shader reads the map for all walls (window form, shutters, blinds,
stairwells, balcony rails); building.py reads the same cells for the real relief of the first row (sills, balconies).
Rules: tiles belong to families that stay together vertically (a stairwell or a row of balconies runs through all
floors) and may only stand next to certain families horizontally."""
import os,sys
import numpy as np
N=64
BLANK,WIN,SHUT,CLOSED,BALC,WIDE,STAIR,BLIND,BOX,PAIR,PANEL,LOUVRE=range(12)
#           tile: (weight per style)   families decide what may meet
FAM={BLANK:'x',WIN:'w',BLIND:'w',BOX:'w',SHUT:'s',CLOSED:'s',BALC:'b',WIDE:'l',STAIR:'n',PAIR:'p',PANEL:'g',LOUVRE:'v'}
V={'x':'x','w':'wb','s':'s','b':'bw','l':'l','n':'n','p':'p','g':'gwl','v':'vg'}                      # what may stand on top of what
H={'x':'wsplbn','w':'wbxnpl','s':'sxn','b':'bwxp','l':'lwxn','n':'wsxlp','p':'pwxbn','g':'gwlv','v':'gv'}    # neighbours along the wall (stairwells and blank bays never touch their own kind)
H={a:set(b)|{c for c in H if a in H[c]} for a,b in H.items()};V={a:set(b)|{c for c in V if a in V[c]} for a,b in V.items()}
STYLE={ # order = row in the file; keep in step with facadeStyle() in src/render/track.ts
 'plaster':{WIN:5,BLIND:2.2,BOX:.8,SHUT:3.2,CLOSED:1.5,BALC:2.2,WIDE:1.2,STAIR:.8,PAIR:1.6,BLANK:.7},
 'grand':{WIN:3.5,BLIND:1.2,BALC:4.5,PAIR:2.6,SHUT:1.8,CLOSED:.9,STAIR:.4,BLANK:.45},
 'sandstone':{WIN:5,BLIND:1.2,SHUT:3.2,CLOSED:1.3,PAIR:3,STAIR:.5,BLANK:.5,BOX:.9},
 'brick':{WIN:3,WIDE:5,BLIND:1.2,PAIR:1.5,STAIR:.8,BLANK:1.3},
 'concrete':{WIDE:5,WIN:3,BLIND:2.4,BALC:3,STAIR:1,BLANK:.9,BOX:.6},
 'glass':{WIN:9,BLIND:3,PANEL:2.2,LOUVRE:1.2,WIDE:2}}
def solve(weights,seed):
    """classic loop: observe the cell with the lowest entropy, propagate, restart on a contradiction"""
    T=sorted(weights);K=len(T);W=np.array([weights[t] for t in T],float);W/=W.sum();R=np.random.default_rng(seed)
    ok=lambda rel:np.array([[FAM[b] in rel[FAM[a]] for b in T] for a in T])
    A={(0,1):ok(H),(0,-1):ok(H).T,(1,0):ok(V),(-1,0):ok(V).T}                                     # (row,column) step → allowed[tile here][tile there]
    for attempt in range(200):
        wave=np.ones((N,N,K),bool);bad=False;noise=R.random((N,N))*1e-3
        while not bad:
            cnt=wave.sum(2)
            if (cnt==1).all(): return np.array(T,np.uint8)[wave.argmax(2)],attempt
            p=wave*W;s=p.sum(2);e=np.log(s)-(p*np.log(W)).sum(2)/s+noise;e[cnt==1]=1e9;j,i=np.unravel_index(e.argmin(),e.shape)
            q=p[j,i]/s[j,i];t=R.choice(K,p=q);wave[j,i]=False;wave[j,i,t]=True;st=[(j,i)]
            while st and not bad:
                j,i=st.pop()
                for (dj,di),M in A.items():
                    a,b=(j+dj)%N,(i+di)%N;n=wave[a,b]&M[wave[j,i]].any(0)
                    if not n.any(): bad=True;break
                    if (n!=wave[a,b]).any(): wave[a,b]=n;st.append((a,b))
    raise RuntimeError('no solution')
_F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../public/assets/env/cities/facades.bin');_M=None
def row(city,kind): return list(STYLE).index({'corrugated':'concrete','concrete_wall':'concrete','curtain_wall':'glass'}.get(kind,'grand' if kind=='plaster' and city=='geneva' else kind))
def offset(seed,L): b=int(min(1,max(0,seed))*255+.5);return (b*37+int(np.float32(L)+.01)*5)%N,(b*11)%N           # same formula as in FACADE_FS
def module(city,kind,seed,L,i,f):
    """module of window axis i on floor f (0 = first floor above the shops)"""
    global _M
    if _M is None: _M=np.fromfile(_F,np.uint8).reshape(-1,N,N)
    x,y=offset(seed,L);return int(_M[row(city,kind),(f+y)%N,(i+x)%N])
if __name__=='__main__':
    out=[]
    for k,(n,w) in enumerate(STYLE.items()):
        m,a=solve(w,100+k);out.append(m);print(n,'restarts',a,{t:round(float((m==t).mean()),3) for t in sorted(w)});print('\n'.join(''.join('.oSsBWnbaP#='[v] for v in r[:48]) for r in m[:7]))
        for ax,rel in((1,H),(0,V)): assert all(FAM[int(b)] in rel[FAM[int(a_)]] for a_,b in zip(m.ravel(),np.roll(m,-1,ax).ravel()))
    np.stack(out).tofile(_F)
