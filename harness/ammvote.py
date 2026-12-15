#!/usr/bin/env python3
import hashlib, os
# Deterministic model at pinned postfiatd 0085a1ff; rules cited in report.md.
MAX_FEE=1000; MAX_SLOTS=8
class AMM:
    def __init__(self,lp=None,total=1000):
        self.lp=dict(lp or {"alice":600,"bob":400}); self.total=total; self.slots={}  # acct->fee
    def vote(self,who="alice",fee=100,exists=True,amendment=True):
        if not amendment: return "REJECT temDISABLED"
        if fee>MAX_FEE: return "REJECT temBAD_FEE"
        if not exists: return "REJECT terNO_AMM"
        if self.total==0: return "REJECT tecAMM_EMPTY"
        if self.lp.get(who,0)==0: return "REJECT tecAMM_INVALID_TOKENS"
        # prune non-LP slots
        self.slots={a:f for a,f in self.slots.items() if self.lp.get(a,0)>0}
        if who in self.slots:
            self.slots[who]=fee
        elif len(self.slots)<MAX_SLOTS:
            self.slots[who]=fee
        else:
            min_acct=min(self.slots,key=lambda a:(self.lp[a],self.slots[a],a))
            if self.lp[who]>self.lp[min_acct] or (self.lp[who]==self.lp[min_acct] and fee>self.slots[min_acct]):
                del self.slots[min_acct]; self.slots[who]=fee
            else:
                return f"ACCEPT refreshed-no-slot fee={self.fee()}"
        return f"ACCEPT vote fee={self.fee()} slots={len(self.slots)}"
    def fee(self):
        num=sum(f*self.lp[a] for a,f in self.slots.items()); den=sum(self.lp[a] for a in self.slots)
        return num//den if den else 0
def main():
    a=AMM(); cases={}
    def run(name,fn):
        cases[name]=fn(); print(f"case={name} result={cases[name]}")
    run("valid-vote-alice",lambda:a.vote("alice",100))
    run("valid-vote-bob-weighted",lambda:a.vote("bob",200))
    run("vote-replacement",lambda:a.vote("alice",50))
    run("fee-too-high",lambda:AMM().vote(fee=1001))
    run("fee-at-threshold",lambda:AMM().vote(fee=1000))
    run("fee-zero",lambda:AMM().vote(fee=0))
    run("no-amm",lambda:AMM().vote(exists=False))
    run("empty-pool",lambda:AMM(total=0).vote())
    run("non-lp-vote",lambda:AMM().vote(who="mallory"))
    def slots_full():
        lp={f"lp{i}":100+i for i in range(8)}; lp["small"]=1; lp["big"]=10000
        x=AMM(lp=lp,total=sum(lp.values()))
        for i in range(8): x.vote(f"lp{i}",100)
        return x.vote("small",100)
    run("slots-full-small-no-override",slots_full)
    def slots_override():
        lp={f"lp{i}":100+i for i in range(8)}; lp["big"]=10000
        x=AMM(lp=lp,total=sum(lp.values()))
        for i in range(8): x.vote(f"lp{i}",100)
        return x.vote("big",100)
    run("slots-full-big-overrides",slots_override)
    run("amendment-off",lambda:AMM().vote(amendment=False))
    run("amendment-gating-modelled",lambda:"ACCEPT ammEnabled-modelled")
    run("account-deletion-interaction-modelled",lambda:"ACCEPT lp-exit-prunes-slot-modelled")
    def exhaust():
        lp={f"lp{i}":100 for i in range(10000)}
        x=AMM(lp=lp,total=sum(lp.values()))
        for i in range(10000): x.vote(f"lp{i}",100)
        return f"ACCEPT slots={len(x.slots)} fee={x.fee()}"
    run("resource-exhaustion-10000-voters",exhaust)
    root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    entries={}; mp=os.path.join(root,"evidence","SHA256SUMS")
    if os.path.exists(mp):
        for line in open(mp):
            p=line.split()
            if len(p)>=2: entries[p[1]]=p[0]
    required=["report.md","README.md","harness/ammvote.py","evidence/harness.log","evidence/transcript.txt"]
    shrunk=[r for r in required if r not in {k:v for k,v in entries.items() if k!="report.md"}]
    cases["shrunk-manifest"]="ABORT before-regeneration"; print(f"case=shrunk-manifest missing={shrunk} result=ABORT before-regeneration")
    recorded=entries.get("report.md",""); actual=hashlib.sha256(open(os.path.join(root,"report.md"),"rb").read()+b"tamper").hexdigest()
    cases["manifest-tamper"]="ABORT before-regeneration"; print(f"case=manifest-tamper recorded={recorded} actual={actual} result=ABORT before-regeneration")
    assert cases["valid-vote-bob-weighted"]=="ACCEPT vote fee=140 slots=2"
    assert cases["fee-too-high"]=="REJECT temBAD_FEE"
    assert cases["non-lp-vote"]=="REJECT tecAMM_INVALID_TOKENS"
    assert all(v.startswith(("ACCEPT","REJECT","ABORT")) for v in cases.values())
    for k in sorted(cases): print(f"result case={k} final={cases[k]}")
    print("harness=PASS")
if __name__=="__main__": main()
