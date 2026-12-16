namespace LawLib.Spatial
/-- Signed numerators over a common positive scale, in one coordinate system. -/
structure Point where
  x : Int
  y : Int
structure Rect where
  crs : Nat
  scale : Nat
  lo : Point
  hi : Point

def valid (r : Rect) := decide
  (0 < r.scale ∧ r.lo.x < r.hi.x ∧ r.lo.y < r.hi.y)
def compatible (a b : Rect) :=
  valid a && valid b && a.crs == b.crs && a.scale == b.scale
def member (r : Rect) (p : Point) :=
  decide (r.lo.x ≤ p.x ∧ p.x ≤ r.hi.x ∧ r.lo.y ≤ p.y ∧ p.y ≤ r.hi.y)
def interior (r : Rect) (p : Point) :=
  decide (r.lo.x < p.x ∧ p.x < r.hi.x ∧ r.lo.y < p.y ∧ p.y < r.hi.y)
def boundary (r : Rect) (p : Point) := member r p && !interior r p
def disjoint (a b : Rect) :=
  decide (a.hi.x < b.lo.x ∨ b.hi.x < a.lo.x ∨ a.hi.y < b.lo.y ∨ b.hi.y < a.lo.y)
def overlap (a b : Rect) :=
  decide (a.lo.x < b.hi.x ∧ b.lo.x < a.hi.x ∧ a.lo.y < b.hi.y ∧ b.lo.y < a.hi.y)
def touching (a b : Rect) := !disjoint a b && !overlap a b

structure Query where
  outer : Rect
  inner : Rect

def check (q : Query) :=
  compatible q.outer q.inner && member q.outer q.inner.lo && member q.outer q.inner.hi
def holds (q : Query) := compatible q.outer q.inner = true ∧
  ∀ p, member q.inner p = true → member q.outer p = true

theorem correct (q : Query) : holds q ↔ check q = true := by
  simp only [holds,check,Bool.and_eq_true,member,decide_eq_true_eq]
  constructor
  · rintro ⟨h,sub⟩
    have v := h
    simp [compatible,valid] at v
    exact ⟨⟨h,sub q.inner.lo (by omega)⟩,sub q.inner.hi (by omega)⟩
  · rintro ⟨⟨h,l⟩,r⟩
    exact ⟨h,fun _ hp => by omega⟩

theorem transitive (a b c : Rect) (h : holds ⟨a,b⟩) (k : holds ⟨b,c⟩) :
    holds ⟨a,c⟩ := by
  refine ⟨?_, fun p hp => h.2 p (k.2 p hp)⟩
  have x := h.1
  have y := k.1
  simp [compatible] at x y ⊢
  exact ⟨⟨⟨x.1.1.1,y.1.1.2⟩,x.1.2.trans y.1.2⟩,x.2.trans y.2⟩

theorem symmetric (a b : Rect) : disjoint a b = disjoint b a := by
  apply Bool.eq_iff_iff.mpr
  simp [disjoint]
  omega
end LawLib.Spatial
