import Consumer.Basic

namespace Consumer.Rules

def eligible (age : Nat) : Prop := Consumer.Basic.adult age

end Consumer.Rules
