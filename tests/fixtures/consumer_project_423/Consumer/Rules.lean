import Consumer.Basic

namespace Consumer.Rules

def eligible (age : Nat) : Prop := Consumer.Basic.adult age

/-- Outside the exporter fragment on purpose: an unbounded
quantifier. On v4.23.0 this must come back as an explicit
UNSUPPORTED from the bridge, never as a verdict. -/
def anyAge : Prop := ∀ n : Nat, n ≥ 18

end Consumer.Rules
