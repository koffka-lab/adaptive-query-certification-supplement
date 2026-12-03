"""Executable exact query policy and immutable record-level certification session."""
from dataclasses import dataclass, replace
from budget_game import ExactGame, F, children

class CertificationPolicy:
    def __init__(self, prices=(1, 1), mode='exact', tie='residual'):
        if mode not in ('exact', 'reactive', 'one_intervention'):
            raise ValueError('unknown planning mode')
        if tie not in ('A', 'B', 'residual'):
            raise ValueError('unknown tie rule')
        self.game = ExactGame(prices)
        if min(self.game.prices) <= 0:
            raise ValueError('prices must be positive')
        self.mode, self.tie = mode, tie

    def scores(self, q, budget, cap, target):
        """target=-1 means wait; 0/1 means current attack on A/B."""
        cap = F(cap)
        if min(q) <= 0 or budget < 0 or cap < 0:
            raise ValueError('scores require a nonterminal, valid state')
        if target not in (-1, 0, 1) or (target >= 0 and budget == 0):
            raise ValueError('invalid announcement')
        planned = budget if self.mode == 'exact' else min(budget, 1) if self.mode == 'one_intervention' else 0
        remaining = max(0, planned - (target >= 0))
        scores, residuals = [], []
        for act in (0, 1):
            p, u, v = children(q, act)
            if self.mode == 'reactive':
                continuation = p*self.game.base(u)+(1-p)*self.game.base(v)
            else:
                continuation = p*self.game.curve(u, remaining)(cap)+(1-p)*self.game.curve(v, remaining)(cap)
            scores.append(self.game.prices[act] + cap*(act == target) + continuation)
            residuals.append(p*self.game.base(u)+(1-p)*self.game.base(v))
        return tuple(scores), tuple(residuals)

    def choose(self, q, budget, cap, target=-1):
        scores, residuals = self.scores(q, budget, cap, target)
        def key(act):
            secondary = residuals[act] if self.tie == 'residual' else -act if self.tie == 'B' else act
            return scores[act], secondary, act
        return min((0, 1), key=key)

    def session(self, m, n, K, t, budget=0, cap=0):
        if any(not isinstance(v, int) for v in (m,n,K,t,budget)) or min(m,n,budget)<0 or not 0<=K<=m+n or F(cap)<0:
            raise ValueError('invalid problem parameters')
        return CertificationSession(self, tuple(range(m)), tuple(range(m,m+n)), K, t, budget, F(cap))

@dataclass(frozen=True)
class CertificationSession:
    policy: CertificationPolicy
    remaining_A: tuple
    remaining_B: tuple
    total: int
    cutoff: int
    budget: int
    cap: F
    history: tuple = ()  # (record identity, stratum, label, announcement, charged price)

    def verdict(self):
        lower = max(0, self.total-len(self.remaining_B))
        upper = min(len(self.remaining_A), self.total)
        if upper <= self.cutoff: return True
        if lower > self.cutoff: return False
        return None

    def quota(self):
        return (self.cutoff+1, len(self.remaining_A)-self.cutoff,
                self.total-self.cutoff, len(self.remaining_B)-self.total+self.cutoff+1)

    def query(self, target=-1):
        if self.verdict() is not None: return None
        act = self.policy.choose(self.quota(), self.budget, self.cap, target)
        return (self.remaining_A if act == 0 else self.remaining_B)[0]

    def observe(self, record, label, target=-1):
        if self.verdict() is not None: raise ValueError('certificate already complete')
        if label not in (0, 1): raise ValueError('label must be binary')
        if record != self.query(target): raise ValueError('record does not match the policy request')
        act = 0 if record in self.remaining_A else 1
        A = tuple(x for x in self.remaining_A if x != record)
        B = tuple(x for x in self.remaining_B if x != record)
        total = self.total-label
        if not 0 <= total <= len(A)+len(B): raise ValueError('label contradicts known total')
        charge = self.policy.game.prices[act]+self.cap*(target == act)
        return replace(self, remaining_A=A, remaining_B=B, total=total,
                       cutoff=self.cutoff-label*(act==0), budget=self.budget-(target>=0),
                       history=self.history+((record, act, label, target, charge),))

    def certificate(self):
        verdict = self.verdict()
        if verdict is None: raise ValueError('decision not certified yet')
        return {'accepts_subgroup_threshold': verdict, 'observations': self.history,
                'paid_cost': sum((x[4] for x in self.history), F(0))}

if __name__ == '__main__':
    policy = CertificationPolicy()
    session = policy.session(4, 3, 2, 0, budget=2, cap=1)
    labels = (0, 0, 0, 0, 1, 1, 0)
    while session.verdict() is None:
        target = 0 if session.budget else -1
        record = session.query(target)
        session = session.observe(record, labels[record], target)
    print(session.certificate())
