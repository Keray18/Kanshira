import wave,struct,math,random
SR=44100
random.seed(7)
def write(name,L,R=None):
    R=R or L
    n=len(L); pk=max(max(abs(x) for x in L),max(abs(x) for x in R),1e-9)
    g=0.9/pk
    w=wave.open(name,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b''.join(struct.pack('<hh',int(max(-1,min(1,L[i]*g))*32767),int(max(-1,min(1,R[i]*g))*32767)) for i in range(n))); w.close()
def noise(n): return [random.uniform(-1,1) for _ in range(n)]
def lp(x,fc):
    a=1-math.exp(-2*math.pi*fc/SR); y=0; o=[]
    for v in x: y+=a*(v-y); o.append(y)
    return o
def hp(x,fc):
    l=lp(x,fc); return [a-b for a,b in zip(x,l)]
def band(x,lo,hi): return hp(lp(x,hi),lo)
def loopify(x,fade):
    n=len(x)-fade; o=x[:n]
    for i in range(fade):
        t=i/fade; o[i]=o[i]*t+x[n+i]*(1-t)
    return o
def mix(*xs):
    return [sum(v) for v in zip(*xs)]
def scale(x,k): return [v*k for v in x]
def lfo(n,f,depth,ph=0): return [1-depth+depth*0.5*(1+math.sin(2*math.pi*f*i/SR+ph)) for i in range(n)]
def rain(N,lowfc,dens):
    base=band(noise(N),600,lowfc)
    drops=[0.0]*N
    for _ in range(int(N/SR*dens)):
        p=random.randrange(N-400); a=random.uniform(.2,1)
        for k in range(300): drops[p+k]+=a*math.sin(k*0.5)*math.exp(-k/40.0)*(random.random()*.6+.4)
    d=hp(drops,1500)
    return mix(scale(base,1.0),scale(d,0.5))
FD=int(SR*1.0)
# rain exterior (12s)
N=SR*12+FD
for nm,fn in (('rain_ext',None),):
    L=loopify(rain(N,7000,160),FD); R=loopify(rain(N,7000,160),FD)
    L=mul=[v*m for v,m in zip(L,lfo(len(L),0.11,0.12))]
    write('S_Rain_Exterior.wav',L,R)
# rain interior: muffled + low room tone
N=SR*12+FD
r=rain(N,7000,160); L=loopify(lp(lp(r,700),500),FD); r=rain(N,7000,160); R=loopify(lp(lp(r,700),500),FD)
room=[0.05*math.sin(2*math.pi*55*i/SR)+0.03*math.sin(2*math.pi*110*i/SR) for i in range(len(L))]
write('S_Rain_Interior.wav',[a*1.0+b for a,b in zip(L,room)],[a*1.0+b for a,b in zip(R,room)])
# rain on tin roof (spatial emitter): dense metallic ticks
N=SR*10+FD; x=[0.0]*N
for _ in range(int(N/SR*90)):
    p=random.randrange(N-2000); a=random.uniform(.15,1); f=random.choice((1800,2300,3100,4200)); 
    for k in range(1800): x[p+k]+=a*math.sin(2*math.pi*f*k/SR)*math.exp(-k/260.0)
x=mix(x,scale(band(noise(N),1500,6000),0.15)); x=loopify(x,FD); write('S_Rain_TinRoof.wav',x)
# drip loop (7s)
N=SR*7; x=[0.0]*N
for t in (0.4,1.9,3.1,4.9,6.0):
    p=int(t*SR); f0=random.uniform(900,1300)
    for k in range(9000):
        ph=2*math.pi*(f0*k/SR+ (f0*0.6)*(1-math.exp(-k/1500.0))*k/SR*0 ); x[p+k]+=0.8*math.sin(2*math.pi*f0*(1+0.8*(1-math.exp(-k/1200.0)))*k/SR)*math.exp(-k/1100.0)
    # tiny splash
    for k in range(500): x[p+k]+=0.15*random.uniform(-1,1)*math.exp(-k/90.0)
x=lp(x,6000); write('S_Drip.wav',x)
# wind (14s) lowpassed noise with slow swell
N=SR*14+FD; w1=lp(lp(noise(N),420),420); w2=lp(lp(noise(N),420),420)
env=lfo(N,0.07,0.7); env2=lfo(N,0.045,0.6,1.3)
L=loopify([a*e for a,e in zip(w1,env)],FD); R=loopify([a*e for a,e in zip(w2,env2)],FD); write('S_Wind.wav',L,R)
# electrical hum (50 Hz, integer cycles, 2s loop)
N=SR*2; x=[0.5*math.sin(2*math.pi*50*i/SR)+0.25*math.sin(2*math.pi*100*i/SR)+0.12*math.sin(2*math.pi*150*i/SR)+0.05*math.sin(2*math.pi*250*i/SR) for i in range(N)]
write('S_ElectricHum.wav',x)
# thunder (distant, slow attack) two variants
for idx,(dur,seed) in enumerate(((11,3),(14,9))):
    random.seed(seed); N=SR*dur
    base=lp(lp(noise(N),180),120)
    rumble=[]
    for i,v in enumerate(base):
        t=i/SR; att=min(1,t/1.4); dec=math.exp(-max(0,t-1.4)/(dur/3.2))
        m=1+0.6*math.sin(2*math.pi*0.9*t+seed)*math.exp(-t/4)
        rumble.append(v*att*dec*m)
    crack=[0.0]*N
    for _ in range(3):
        p=int(random.uniform(1.0,3.5)*SR); 
        seg=lp(noise(int(SR*1.6)),500)
        for k,v in enumerate(seg): crack[p+k]+=v*math.exp(-k/(SR*0.45))*min(1,k/(SR*.25))*0.55
    x=mix(rumble,crack)
    write('S_Thunder_%d.wav'%(idx+1),x,[a*0.9 for a in x])
# UI sounds
random.seed(5)
N=int(SR*0.09); x=[math.sin(2*math.pi*620*i/SR)*math.exp(-i/(SR*0.018))*0.5+random.uniform(-1,1)*math.exp(-i/(SR*0.004))*0.3 for i in range(N)]
write('S_UI_Click.wav',lp(x,3500))
N=int(SR*0.55); x=band(noise(N),900,5000); x=[v*(math.exp(-((i-N*0.25)**2)/(2*(N*0.12)**2))+0.5*math.exp(-((i-N*0.6)**2)/(2*(N*0.08)**2))) for i,v in enumerate(x)]
write('S_UI_Paper.wav',x)
print("ok")
