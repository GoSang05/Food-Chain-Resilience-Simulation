"""Original-PDF mechanics; identical physiology and fire rules for both networks.
Agents are abstract H1,H2,P1,P2, not measured wildlife populations.
"""
import numpy as np
from numba import njit

@njit(cache=True)
def ignite_step(grass, burning, refractory, uniforms, fuel_prob, bare_prob):
    """One synchronous bounded Moore-neighborhood spread; no wrap or reignition."""
    n=len(grass);new=np.zeros((n,n),np.bool_)
    for x in range(n):
        for y in range(n):
            if burning[x,y]:
                for dx in range(-1,2):
                    for dy in range(-1,2):
                        a=x+dx;b=y+dy
                        if (dx!=0 or dy!=0) and 0<=a<n and 0<=b<n and not burning[a,b] and refractory[a,b]==0:
                            # One independent chance per directed burning edge, provided by target/direction.
                            u=uniforms[a,b,(dx+1)*3+dy+1]
                            if u < (fuel_prob if grass[a,b] else bare_prob):new[a,b]=True
    return new

@njit(cache=True)
def simulate(seed, web, fire, size, ticks, ignition, grass_fraction, initial, gain, p0,
             density_feedback, turn, move_cost, grass_time, burn_time, fuel_p, bare_p,
             mortality, guard):
    np.random.seed(seed)
    # Fixed storage is a failure guard; overflow raises rather than truncating births.
    x=np.zeros(guard);y=np.zeros(guard);heading=np.zeros(guard);energy=np.zeros(guard)
    kind=np.zeros(guard,np.int64);alive=np.zeros(guard,np.bool_)
    total=0
    grass=np.random.random((size,size))<grass_fraction
    timer=np.zeros((size,size),np.int64);refractory=np.zeros_like(timer)
    burning=np.zeros((size,size),np.bool_);ever=np.zeros_like(burning)
    for s in range(4):
        for k in range(initial[s]):
            x[total]=np.random.random()*size;y[total]=np.random.random()*size
            heading[total]=np.random.random()*2*np.pi
            energy[total]=np.random.random()*2*gain[s];kind[total]=s;alive[total]=True;total+=1
    trace=np.zeros((ticks+1,5),np.int64)
    deaths=np.zeros((ticks+1,3),np.int64) # starvation,predation,fire
    diets=np.zeros((ticks+1,4,4),np.int64)
    firestats=np.zeros((ticks+1,3),np.int64) # active,cumulative burned,new burning
    end_fire=-1
    # Each cell holds a linked list of animals; rebuilt after movement each tick.
    head=np.full((size,size),-1,np.int64);nxt=np.full(guard,-1,np.int64)
    for s in range(4):trace[0,s]=initial[s]
    trace[0,4]=grass.sum()
    for t in range(1,ticks+1):
        # Separate deterministic environment stream: consumes no animal RNG draws.
        # NumPy/Numba RNG cannot be split here; independent precomputed seed per tick
        # is used and animal stream is subsequently reseeded, same in all four arms.
        np.random.seed((seed+1000003*t+991)%2147483647)
        if fire and t==ignition:burning[size//2,size//2]=True
        if fire and burning.any():
            ever|=burning
            for a in range(size):
                for b in range(size):
                    if burning[a,b]:grass[a,b]=False;timer[a,b]=burn_time;refractory[a,b]=burn_time
            env=np.random.random((size,size,9))
            next_fire=ignite_step(grass,burning,refractory,env,fuel_p,bare_p)
        else:next_fire=np.zeros_like(burning)
        firestats[t,0]=burning.sum();firestats[t,1]=ever.sum();firestats[t,2]=next_fire.sum()
        np.random.seed((seed+1000003*t+71933)%2147483647)
        counts=np.zeros(4,np.int64)
        for i in range(total):
            if alive[i]:counts[kind[i]]+=1
        # Compact once per tick: newborns enter the next tick, never update twice.
        m=0
        for i in range(total):
            if alive[i]:
                x[m]=x[i];y[m]=y[i];heading[m]=heading[i];energy[m]=energy[i];kind[m]=kind[i];alive[m]=True;m+=1
        for i in range(m,total):alive[i]=False
        total=m;start_total=total
        head[:,:]=-1
        for i in range(start_total):
            heading[i]+=(np.random.random()*2-1)*turn*np.pi/180
            nx=(x[i]+np.cos(heading[i]))%size;ny=(y[i]+np.sin(heading[i]))%size
            a=int(nx);b=int(ny)
            # Avoid destinations containing fire by a reverse one-step move.
            if burning[a,b]:
                nx=(x[i]-np.cos(heading[i]))%size;ny=(y[i]-np.sin(heading[i]))%size
                heading[i]+=np.pi
            x[i]=nx;y[i]=ny;energy[i]-=move_cost
            a=int(nx);b=int(ny);nxt[i]=head[a,b];head[a,b]=i
        order=np.random.permutation(start_total)
        for oi in range(start_total):
            i=order[oi]
            if not alive[i]:continue
            s=kind[i];a=int(x[i]);b=int(y[i])
            if burning[a,b] and np.random.random()<mortality:
                alive[i]=False;deaths[t,2]+=1;continue
            if s<2:
                if grass[a,b]:energy[i]+=gain[s];grass[a,b]=False;timer[a,b]=grass_time+1
            else:
                # At most one prey per tick. Random reservoir selection gives equal
                # opportunity to available edible individuals; no extra feeding turn.
                j=head[a,b];chosen=-1;eligible=0
                while j!=-1:
                    if alive[j] and kind[j]<2 and (web or kind[j]==s-2):
                        eligible+=1
                        if np.random.random()<1.0/eligible:chosen=j
                    j=nxt[j]
                if chosen>=0:
                    alive[chosen]=False;energy[i]+=gain[s];deaths[t,1]+=1;diets[t,s,kind[chosen]]+=1
            if energy[i]<0:
                alive[i]=False;deaths[t,0]+=1;continue
            prob=p0[s]*np.exp(-density_feedback*max(counts[s]/initial[s]-1.,0.))
            if np.random.random()<prob:
                if total>=guard:raise ValueError('Agent capacity guard reached; run invalid')
                energy[i]/=2;x[total]=x[i];y[total]=y[i];heading[total]=np.random.random()*2*np.pi
                energy[total]=energy[i];kind[total]=s;alive[total]=True;total+=1
        # Newly burned patches and normally eaten patches have separate regeneration clocks.
        for a in range(size):
            for b in range(size):
                if not burning[a,b]:
                    if refractory[a,b]>0:refractory[a,b]-=1
                    if timer[a,b]>0:
                        timer[a,b]-=1
                        if timer[a,b]==0:grass[a,b]=True
        if fire and burning.any() and not next_fire.any():end_fire=t
        burning=next_fire
        for i in range(total):
            if alive[i]:trace[t,kind[i]]+=1
        trace[t,4]=grass.sum()
    return trace,deaths,diets,firestats,end_fire
