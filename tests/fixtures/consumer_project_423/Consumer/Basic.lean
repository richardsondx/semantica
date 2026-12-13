namespace Consumer.Basic

/-- The predicate lives in its own module on purpose: the workspace
bridge must resolve declarations through the consumer's real import
graph, not by copying files into a standalone project. The exporter
unfolds helper definitions like this one; a cross-module Nat
constant is outside its fragment and is refused, not approximated. -/
def adult (age : Nat) : Prop := age ≥ 18

end Consumer.Basic
