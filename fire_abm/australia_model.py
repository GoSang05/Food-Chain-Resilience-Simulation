"""Australian-PDF network: seven animal taxa and three plant resources.
Names and links from user diagram; physiology remains an educational scenario.
"""
import numpy as np
from numba import njit
from .model import ignite_step

@njit(cache=True)
def plant_at(a,b):
    """Declared synthetic habitat mix E20%, understory30%, ground50%."""
    q=(a+b)%10
    return 0 if q<2 else 1 if q<5 else 2

@njit(cache=True)
def simulate(seed, web, fire, size, ticks, ignition, grass_fraction, initial, gain, p0,
             density_feedback, turn, move_cost, grass_time, burn_time, fuel_p, bare_p,
             mortality, guard, fire_radius, sense, birth_energy_factor, preference, capture_prob, food):
    np.random.seed(seed)
    # Fixed storage is a failure guard; overflow raises rather than truncating births.
    x=np.zeros(guard);y=np.zeros(guard);heading=np.zeros(guard);energy=np.zeros(guard)
    kind=np.zeros(guard,np.int64);alive=np.zeros(guard,np.bool_)
    total=0
    n_animal=len(initial)
    n_herb=4
    n_plant=3
    grass=np.random.random((size,size))<grass_fraction
    timer=np.zeros((size,size),np.int64);refractory=np.zeros_like(timer)
    burning=np.zeros((size,size),np.bool_);ever=np.zeros_like(burning)
    for s in range(n_animal):
        for k in range(initial[s]):
            x[total]=np.random.random()*size;y[total]=np.random.random()*size
            heading[total]=np.random.random()*2*np.pi
            energy[total]=np.random.random()*2*gain[s];kind[total]=s;alive[total]=True;total+=1
    trace=np.zeros((ticks+1,n_animal+n_plant),np.int64)
    deaths=np.zeros((ticks+1,3),np.int64) # starvation,predation,fire
    diets=np.zeros((ticks+1,n_animal,n_animal),np.int64)
    firestats=np.zeros((ticks+1,3),np.int64) # active,cumulative burned,new burning
    end_fire=-1
    # Each cell holds a linked list of animals; rebuilt after movement each tick.
    head=np.full((size,size),-1,np.int64);nxt=np.full(guard,-1,np.int64)
    for s in range(n_animal):trace[0,s]=initial[s]
    
    for a in range(size):
        for b in range(size):
            if grass[a,b]:trace[0,n_animal+plant_at(a,b)]+=1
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
            for a in range(size):
                for b in range(size):
                    if (a-size//2)**2+(b-size//2)**2>fire_radius**2:next_fire[a,b]=False
        else:next_fire=np.zeros_like(burning)
        firestats[t,0]=burning.sum();firestats[t,1]=ever.sum();firestats[t,2]=next_fire.sum()
        np.random.seed((seed+1000003*t+71933)%2147483647)
        counts=np.zeros(n_animal,np.int64)
        for i in range(total):
            if alive[i]:counts[kind[i]]+=1
        # Compact once per tick: newborns enter the next tick, never update twice.
        m=0
        for i in range(total):
            if alive[i]:
                x[m]=x[i];y[m]=y[i];heading[m]=heading[i];energy[m]=energy[i];kind[m]=kind[i];alive[m]=True;m+=1
        for i in range(m,total):alive[i]=False
        total=m;start_total=total
        for stage in range(2):
            head[:,:]=-1
            before_next=np.full(guard,-1,np.int64)
            for i in range(start_total):
                a=int(x[i]);b=int(y[i]);before_next[i]=head[a,b];head[a,b]=i
            # Frozen pre-move neighborhood: all agents see the same time slice.
            target_x=x[:start_total].copy();target_y=y[:start_total].copy()
            for i in range(start_total):
                s=kind[i]
                if (s<n_herb)!=(stage==0):continue
                best=-1.;tx=x[i];ty=y[i]
                for dx in range(-sense,sense+1):
                    for dy in range(-sense,sense+1):
                        a=(int(x[i])+dx)%size;b=(int(y[i])+dy)%size
                        if burning[a,b]:continue
                        value=0.
                        if s<n_herb:
                            if grass[a,b]:value=food[s,n_animal+plant_at(a,b)]
                        else:
                            j=head[a,b]
                            while j!=-1:
                                if kind[j]<n_herb:
                                    value+=food[s,kind[j]]
                                j=before_next[j]
                        if value>0:
                            score=value/(1+dx*dx+dy*dy)+np.random.random()*1.e-5
                            if score>best:best=score;tx=a+.5;ty=b+.5
                if best>0:target_x[i]=tx;target_y[i]=ty
                else:target_x[i]=-999.
            head[:,:]=-1
            for i in range(start_total):
                if (kind[i]<n_herb)!=(stage==0):continue
                heading[i]+=(np.random.random()*2-1)*turn*np.pi/180
                nx=(x[i]+np.cos(heading[i]))%size;ny=(y[i]+np.sin(heading[i]))%size
                if target_x[i]>-900:
                    dx=target_x[i]-x[i];dy=target_y[i]-y[i]
                    if dx>size/2:dx-=size
                    if dx<-size/2:dx+=size
                    if dy>size/2:dy-=size
                    if dy<-size/2:dy+=size
                    length=np.sqrt(dx*dx+dy*dy)
                    if length==0:nx=x[i];ny=y[i]
                    if length>0:
                        nx=(x[i]+dx/max(1.,length))%size;ny=(y[i]+dy/max(1.,length))%size
                        heading[i]=np.arctan2(dy,dx)
                a=int(nx);b=int(ny)
                # Avoid destinations containing fire by a reverse one-step move.
                if burning[a,b]:
                    nx=(x[i]-np.cos(heading[i]))%size;ny=(y[i]-np.sin(heading[i]))%size
                    heading[i]+=np.pi
                x[i]=nx;y[i]=ny;energy[i]-=move_cost
                a=int(nx);b=int(ny)
        head[:,:]=-1
        for i in range(start_total):
            a=int(x[i]);b=int(y[i]);nxt[i]=head[a,b];head[a,b]=i
        order=np.random.permutation(start_total)
        for oi in range(start_total):
            i=order[oi]
            if not alive[i]:continue
            s=kind[i];a=int(x[i]);b=int(y[i])
            if burning[a,b] and np.random.random()<mortality:
                alive[i]=False;deaths[t,2]+=1;continue
            if s<n_herb:
                if grass[a,b] and food[s,n_animal+plant_at(a,b)]>0:energy[i]+=gain[s];grass[a,b]=False;timer[a,b]=grass_time+1
            else:
                # One prey at most; normalized diet weights govern reservoir selection.
                j=head[a,b];chosen=-1;eligible=0.
                while j!=-1:
                    if alive[j] and kind[j]<n_herb and food[s,kind[j]]>0:
                        weight=food[s,kind[j]]
                        eligible+=weight
                        if np.random.random()<weight/eligible:chosen=j
                    j=nxt[j]
                if chosen>=0 and np.random.random()<capture_prob:
                    alive[chosen]=False;energy[i]+=gain[s];deaths[t,1]+=1;diets[t,s,kind[chosen]]+=1
            if energy[i]<0:
                alive[i]=False;deaths[t,0]+=1;continue
            prob=p0[s]*np.exp(-density_feedback*max(counts[s]/initial[s]-1.,0.))
            if energy[i]>=birth_energy_factor*gain[s] and np.random.random()<prob:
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
        
        for a in range(size):
            for b in range(size):
                if grass[a,b]:trace[t,n_animal+plant_at(a,b)]+=1
    return trace,deaths,diets,firestats,end_fire
