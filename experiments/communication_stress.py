"""Synthetic message-level stress test, separate from physical-layer RL.
One slot per hop or ACK; no actual radio traffic. All probabilities assumed.
"""
import argparse
import json
from pathlib import Path
import numpy as np

SCENARIOS = {
    "Normal": (.04,.8,.03),
    "Severe": (.25,.3,.2),
    "Extreme": (.55,.12,.45),
    "Partition": (1.,0.,1.),
}

def compare(scenario="Severe", messages=200, deadline=12, seed=42,
            relay_available=True, ris_available=True):
    if scenario not in SCENARIOS or not 1<=messages<=100000 or not 1<=deadline<=100:
        raise ValueError("Invalid scenario, message count or deadline")
    outage,recovery,loss=SCENARIOS[scenario]
    rng=np.random.default_rng(seed)
    # Common random traces for all policies. Links: direct, RIS, A-R, R-B.
    up=np.ones((messages,deadline,4),dtype=bool)
    up[:,0,:]=rng.random((messages,4))>=outage
    transition=rng.random((messages,deadline,4))
    common=rng.random((messages,deadline))<outage*.25
    for t in range(1,deadline):
        up[:,t]=np.where(up[:,t-1],transition[:,t]>=outage,transition[:,t]<recovery)
    up &= ~common[:,:,None]
    if not relay_available: up[:,:,2:]=False
    if not ris_available: up[:,:,1]=False
    success=up & (rng.random(up.shape)>=loss)
    ack=up & (rng.random(up.shape)>=loss)
    output=[]
    for policy in ("Direct","RIS fallback","Cooperative"):
        delivered=confirmed=attempts=0
        delays=[]
        trace=[]
        for m in range(messages):
            received=False; confirmed_message=False; relay_has=False; used=0
            for t in range(deadline):
                # Only past outcomes affect decisions, never current hidden link state.
                if policy=="Direct": link=0
                elif policy=="RIS fallback": link=t%2 if ris_available else 0
                else:
                    order=[0]+([1] if ris_available else [])+([2] if relay_available else [])
                    link=3 if relay_has else order[t%len(order)]
                if received:
                    # ACK follows the last successful route; relay ACK takes two hops.
                    link=last_link
                    used+=1
                    ok=bool(ack[m,t,link])
                    if link==3:
                        if ack_stage==0 and ok: ack_stage=1; ok=False
                        elif ack_stage==1: ok=bool(ack[m,t,2])
                    event="ACK" if ok else "ACK pending"
                    if ok: confirmed_message=True
                else:
                    used+=1
                    ok=bool(success[m,t,link])
                    if link==2:
                        relay_has=ok
                        event="Relay buffered" if ok else "Hop failed"
                    else:
                        event="Received" if ok else "Link failed"
                        if ok:
                            received=True; last_link=link; ack_stage=0
                            delays.append(t+1)
                if m==0: trace.append(dict(slot=t+1,link=("Direct","RIS","A to relay","Relay to B")[link],event=event))
                if confirmed_message: break
            delivered+=int(received);confirmed+=int(confirmed_message);attempts+=used
        output.append(dict(policy=policy,messages=messages,delivered=delivered,
            confirmed=confirmed,delivery_percent=100*delivered/messages,
            confirmed_percent=100*confirmed/messages,deadline_misses=messages-delivered,
            mean_delivery_slots=float(np.mean(delays)) if delays else None,
            transmissions=attempts,transmissions_per_delivery=attempts/delivered if delivered else None,
            first_message_trace=trace,simulation_only=True))
    return output

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--messages",type=int,default=200)
    p.add_argument("--deadline",type=int,default=12)
    p.add_argument("--seeds",type=int,default=10)
    p.add_argument("--output",default="communication_results.json")
    a=p.parse_args()
    if a.seeds<1: p.error("Positive seed count required")
    with Path(a.output).open("x",encoding="utf-8") as f:
        rows=[dict(r,scenario=s,seed=i) for s in SCENARIOS for i in range(a.seeds)
              for r in compare(s,a.messages,a.deadline,i)]
        json.dump(dict(simulation_only=True,results=rows),f,indent=2,allow_nan=False)
if __name__=="__main__": main()
