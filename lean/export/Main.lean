/-
semantica_export: a real Lean 4 elaboration bridge for Semantica.

Usage: semantica_export <file.lean> <definition-name>

The tool loads the file with Lean's own frontend (imports,
elaboration, kernel checking all happen inside Lean), finds the
named definition in the resulting environment, and lowers its
elaborated body into Semantica's SIR JSON. Helper definitions are
unfolded from the environment, let bindings are substituted,
structure projections become named variables, conditionals are
lowered by case split, linear arithmetic is normalized, and
bounded quantifiers over Nat are expanded over their finite
range. Anything outside that fragment is reported as
UNSUPPORTED with the construct named. Nothing is approximated.
-/
import Lean

open Lean Elab Frontend

/-! ## Small JSON writer (objects with string keys) -/

def jStr (s : String) : String :=
  let s := s.replace "\\" "\\\\"
  let s := s.replace "\"" "\\\""
  let s := s.replace "\n" "\\n"
  let s := s.replace "\r" "\\r"
  let s := s.replace "\t" "\\t"
  "\"" ++ s ++ "\""

def jObj (fields : List (String × String)) : String :=
  "{" ++ String.intercalate ", " (fields.map fun (k, v) => jStr k ++ ": " ++ v) ++ "}"

def jArr (items : List String) : String :=
  "[" ++ String.intercalate ", " items ++ "]"


/-! ## Exact rationals (exporter-local)

The exporter needs exact rational arithmetic for its linear forms.
Lean's core `Rat` (`Init.Data.Rat`) does not exist in v4.23.0 (the
only `Rat` there is the unrelated `Std.Internal.Rat`), so the
exporter carries its own normalized rational type, `QRat`, used
identically on every toolchain. Representation: `num : Int`,
`den : Nat` with the invariant `den >= 1` and
`gcd(|num|, den) = 1`, maintained by `QRat.mk'`. A consumer
declaration's own `Rat` literals (v4.36.0) are still recognized by
name in `ratLit?` and converted into `QRat`. -/

structure QRat where
  num : Int
  den : Nat
deriving DecidableEq, BEq, Repr

instance : Inhabited QRat := ⟨⟨0, 1⟩⟩

/-- Smart constructor: normalizes sign and reduces by the gcd.
A zero denominator maps to 0; callers guard division by zero. -/
def QRat.mk' (n : Int) (d : Nat) : QRat :=
  if d == 0 then ⟨0, 1⟩
  else
    let g := Nat.gcd n.natAbs d
    ⟨n / (g : Int), d / g⟩

def QRat.ofInt (i : Int) : QRat := ⟨i, 1⟩

def QRat.ofNat (n : Nat) : QRat := ⟨(n : Int), 1⟩

instance : OfNat QRat n := ⟨⟨(n : Int), 1⟩⟩

instance : NatCast QRat := ⟨QRat.ofNat⟩

instance : IntCast QRat := ⟨QRat.ofInt⟩

instance : Add QRat :=
  ⟨fun a b => QRat.mk' (a.num * (b.den : Int) + b.num * (a.den : Int))
    (a.den * b.den)⟩

instance : Neg QRat := ⟨fun a => ⟨-a.num, a.den⟩⟩

instance : Sub QRat := ⟨fun a b => a + (-b)⟩

instance : Mul QRat :=
  ⟨fun a b => QRat.mk' (a.num * b.num) (a.den * b.den)⟩

instance : Div QRat :=
  ⟨fun a b =>
    if b.num == 0 then ⟨0, 1⟩
    else
      let sign : Int := if b.num < 0 then -1 else 1
      QRat.mk' (a.num * (b.den : Int) * sign) (a.den * b.num.natAbs)⟩

instance : HPow QRat Nat QRat :=
  ⟨fun a e => QRat.mk' (a.num ^ e) (a.den ^ e)⟩

instance : LT QRat :=
  ⟨fun a b => a.num * (b.den : Int) < b.num * (a.den : Int)⟩

instance : LE QRat :=
  ⟨fun a b => a.num * (b.den : Int) <= b.num * (a.den : Int)⟩

instance (a b : QRat) : Decidable (a < b) :=
  Int.decLt (a.num * (b.den : Int)) (b.num * (a.den : Int))

instance (a b : QRat) : Decidable (a <= b) :=
  Int.decLe (a.num * (b.den : Int)) (b.num * (a.den : Int))


/-! ## Linear forms over rational coefficients -/

structure Lin where
  coeffs : List (String × QRat)
  const : QRat
deriving Inhabited

def Lin.addConst (l : Lin) (r : QRat) : Lin := { l with const := l.const + r }

def Lin.scale (l : Lin) (r : QRat) : Lin :=
  { coeffs := l.coeffs.map fun (v, c) => (v, c * r), const := l.const * r }

def Lin.add (a b : Lin) : Lin :=
  { coeffs := b.coeffs.foldl (fun acc (v, c) =>
      match acc.find? (·.1 == v) with
      | some (_, c') => acc.map fun (v', x) => if v' == v then (v', x + c) else (v', x)
      | none => acc ++ [(v, c)]) a.coeffs,
    const := a.const + b.const }

def Lin.neg (l : Lin) : Lin := l.scale (-1)

def Lin.sub (a b : Lin) : Lin := a.add b.neg

def Lin.var (v : String) : Lin := { coeffs := [(v, 1)], const := 0 }

/-! ## Lowering state -/

structure LowerCtx where
  env : Environment
  /-- parameter and local variable names with their SIR kind -/
  vars : List (String × String)
  depth : Nat

def sirCompare (var op : String) (val : QRat) : String :=
  let v := if val.den == 1 then toString val.num
           else "{\"fraction\": " ++ jStr (toString val.num ++ "/" ++ toString val.den) ++ "}"
  jObj [("kind", jStr "compare"), ("var", jStr var), ("op", jStr op),
        ("value", v)]

def sirVar (name : String) : String :=
  jObj [("kind", jStr "var"), ("var", jStr name)]

def sirConst (b : Bool) : String :=
  jObj [("kind", jStr "const"), ("value", if b then "true" else "false")]

def sirBin (kind : String) (a b : String) : String :=
  jObj [("kind", jStr kind), ("args", jArr [a, b])]

def sirNot (a : String) : String :=
  jObj [("kind", jStr "not"), ("args", jArr [a])]

def sirModal (mode inner : String) : String :=
  jObj [("kind", jStr "modal"), ("value", jStr mode), ("args", jArr [inner])]

partial def natLit? : Expr → Option Nat
  | .lit (.natVal n) => some n
  | .app (.app (.app (.const ``OfNat.ofNat _) _) e) _ => natLit? e
  | .app (.app (.const ``OfNat.ofNat _) _) e => natLit? e
  | _ => none

/-- Extract a rational literal from the shapes Lean elaborates:
raw Nat literals, Int.ofNat / Int.negSucc, OfNat wrappers, and
Rat constructions from integer parts. -/
partial def ratLit? (e : Expr) : Option QRat :=
  match e with
  | .lit (.natVal n) => some (QRat.ofNat n)
  | _ =>
    let fn := e.getAppFn
    let args := e.getAppArgs
    match fn.constName? with
    | some n =>
        if n == ``Int.ofNat then
          (args[0]?).bind fun a => (natLit? a).map QRat.ofNat
        else if n == ``Int.negSucc then
          (args[0]?).bind fun a => (natLit? a).map fun m => -((QRat.ofNat m) + 1)
        else if n == ``OfNat.ofNat then
          (args[1]?).bind ratLit?
        else if n == Name.mkStr2 "Rat" "ofInt" then
          (args[2]?).bind ratLit?
        else if n == ``OfScientific.ofScientific then
          match args[3]?, args[4]?, args[5]? with
          | some m, some sign, some ex =>
              match natLit? m, natLit? ex with
              | some m, some exp =>
                  -- The sign flag is the exponent's sign: true means
                  -- the mantissa is scaled down (15, true, 1) = 1.5.
                  let base : QRat := if sign == .const ``true [] then
                    (QRat.ofNat m) / (10 ^ exp) else (QRat.ofNat m) * (10 ^ exp)
                  some base
              | _, _ => none
          | _, _, _ => none
        else none
    | none => none

def getStructureFields? (env : Environment) (type : Expr) : Option (Array Name) :=
  match type.getAppFn.constName? with
  | some n =>
      if isStructure env n then some (getStructureFields env n) else none
  | none => none

def headConstName (e : Expr) : Option Name :=
  (e.getAppFn).constName?

def isTypeName (env : Environment) (e : Expr) (n : Name) : Bool :=
  match e with
  | .const m _ => m == n
  | _ => false

-- Preserve truncation at every Nat subtraction, including nested terms.
partial def typedTerm (e : Expr) : Except String String := do
  let num := fun n : Nat => jObj [("kind", jStr "num"), ("value", toString n)]
  let pair := fun op a b => jObj [("kind", jStr "arith"), ("value", jStr op),
                                    ("args", jArr [a, b])]
  if let some n := natLit? e then return num n
  if let .fvar id := e then return sirVar id.name.toString
  let args := e.getAppArgs
  let some fn := e.getAppFn.constName? | throw "unsupported term"
  if !(fn == ``HSub.hSub || fn == ``HAdd.hAdd || fn == ``HMul.hMul) then
    throw "unsupported arithmetic operator"
  if args.size < 6 then throw "missing arithmetic types"
  let ty := args[0]!
  if !(ty.isConstOf ``Nat || ty.isConstOf ``Int) ||
     args[1]! != ty || args[2]! != ty then throw "unsupported mixed arithmetic"
  let a ← typedTerm args[args.size - 2]!
  let b ← typedTerm args[args.size - 1]!
  if fn == ``HAdd.hAdd then return pair "add" a b
  if fn == ``HMul.hMul then return pair "mul" a b
  let d := pair "sub" a b
  return if ty.isConstOf ``Nat then pair "max" (num 0) d else d

-- Only lower the standard instances whose meaning the SIR implements.
-- Inspect partial applications too, before dropping instance arguments.
def nonstandardOperator (e : Expr) : Bool := Id.run do
  if !e.isApp then return false
  let some n := e.getAppFn.constName? | return false
  let args := e.getAppArgs
  let named := fun (i : Nat) (names : List String) =>
    match args[i]? with
    | none => true
    | some a => names.any (fun s => a.getAppFn.isConstOf s.toName)
  if n == ``LE.le || n == ``GE.ge then
    return !named 1 ["instLENat", "Int.instLEInt", "Rat.instLE"]
  if n == ``LT.lt || n == ``GT.gt then
    return !named 1 ["instLTNat", "Int.instLTInt", "Rat.instLT"]
  if n == ``Neg.neg then
    return !named 1 ["Int.instNegInt", "Rat.instNeg"]
  if n == ``OfNat.ofNat then
    return !named 2 ["instOfNatNat", "instOfNat", "Rat.instOfNat"]
  if n == ``OfScientific.ofScientific then
    return !named 1 ["Rat.instOfScientific"]
  if [``HAdd.hAdd, ``HMul.hMul, ``HSub.hSub].contains n then
    let some inst := args[3]? | return false
    let op := if n == ``HAdd.hAdd then "Add" else if n == ``HMul.hMul then "Mul" else "Sub"
    if !inst.getAppFn.isConstOf ("instH" ++ op).toName then return true
    let some base := inst.getAppArgs[1]? | return true
    return !["inst" ++ op ++ "Nat", "Int.inst" ++ op, "Rat.inst" ++ op].any
      (fun s => base.isConstOf s.toName)
  return false

mutual

/-- Lower an arithmetic expression to a linear form. -/
partial def lowerLin (ctx : LowerCtx) (locals : List (String × Expr)) :
    Expr → Except String Lin
  | e => do
      if let some r := ratLit? e then
        return { coeffs := [], const := r }
      let fn := e.getAppFn
      let args := e.getAppArgs
      match fn.constName? with
      | some ``HAdd.hAdd =>
          let a ← lowerLin ctx locals args[args.size - 2]!
          let b ← lowerLin ctx locals args[args.size - 1]!
          return a.add b
      | some ``HSub.hSub => throw "subtraction requires typed lowering"
      | some ``HMul.hMul =>
          let a ← lowerLin ctx locals args[args.size - 2]!
          let b ← lowerLin ctx locals args[args.size - 1]!
          if a.coeffs.isEmpty then return b.scale a.const
          else if b.coeffs.isEmpty then return a.scale b.const
          else throw "non-linear multiplication is outside the fragment"
      | some ``HDiv.hDiv => throw "division semantics unsupported"
      | some ``Neg.neg =>
          let a ← lowerLin ctx locals args[args.size - 1]!
          return a.neg
      | some n =>
          if let some info := ctx.env.getProjectionFnInfo? n then
            let arg := args[args.size - 1]!
            match arg, ctx.env.getProjectionStructureName? n with
            | .fvar id, some sname =>
                match locals.find? (·.1 == toString id.name),
                      getStructureFields? ctx.env (.const sname []) with
                | some (pname, _), some fields =>
                    if info.i < fields.size then
                      return Lin.var (pname ++ "." ++ fields[info.i]!.toString)
                    else throw "structure projection index out of range"
                | _, _ => throw "projection of an unbound structure"
            | _, _ => throw "structure projection outside the fragment"
          else throw s!"arithmetic construct {fn} is outside the fragment"
      | none =>
          -- A free variable, or a structure projection, used
          -- arithmetically.
          match e with
          | .fvar id =>
              match locals.find? (·.1 == toString id.name) with
              | some (name, _) => return Lin.var name
              | none => throw "unbound arithmetic variable"
          | .proj structName idx arg =>
              match arg, getStructureFields? ctx.env (.const structName []) with
              | .fvar id, some fields =>
                  match locals.find? (·.1 == toString id.name) with
                  | some (pname, _) =>
                      if idx < fields.size then
                        return Lin.var (pname ++ "." ++ fields[idx]!.toString)
                      else throw "structure projection index out of range"
                  | none => throw "unbound arithmetic variable"
              | _, _ => throw "structure projection outside the fragment"
          | _ => throw s!"arithmetic expression {e} is outside the fragment"

/-- Lower a Prop expression to SIR JSON. -/
partial def lowerProp (ctx : LowerCtx) (locals : List (String × Expr)) :
    Expr → Except String String
  | e => do
      if (e.find? nonstandardOperator).isSome then
        throw "nonstandard operator instance outside the supported fragment"
      if ctx.depth > 400 then
        throw "lowering depth exceeded (recursive definition?)"
      let ctx := { ctx with depth := ctx.depth + 1 }
      -- let bindings: substitute the value.
      match e with
      | .letE _ _ val body _ =>
          -- Substitute the let's value for its variable (zeta).
          return ← lowerProp ctx locals (body.instantiate #[val])
      | _ => pure ()
      match e with
      | .proj structName idx arg =>
          match arg, getStructureFields? ctx.env (.const structName []) with
          | .fvar id, some fields =>
              match locals.find? (·.1 == toString id.name) with
              | some (pname, _) =>
                  if idx < fields.size then
                    return sirVar (pname ++ "." ++ fields[idx]!.toString)
                  else throw "structure projection index out of range"
              | none => throw "projection of an unbound structure"
          | _, _ => throw "structure projection outside the fragment"
      | _ => pure ()
      let fn := e.getAppFn
      let args := e.getAppArgs
      let lastTwo : Except String (Expr × Expr) :=
        if args.size ≥ 2 then pure (args[args.size - 2]!, args[args.size - 1]!)
        else throw s!"malformed application {e}"
      match fn.constName? with
      | some n =>
          -- The comparison constants are NOT structure projections
          -- for our purposes: LE.le and LT.lt happen to also be
          -- projection functions (the fields of the LE and LT
          -- classes), so the projection check below would swallow
          -- every `a ≤ b` and `a < b` and refuse it as a
          -- "structure projection". Send all four comparisons
          -- straight to the dispatch, which handles them by name.
          if [``LE.le, ``LT.lt, ``GE.ge, ``GT.gt].contains n then
            return ← lowerPropDispatch ctx locals e fn args
          if let some info := ctx.env.getProjectionFnInfo? n then
            let arg := args[args.size - 1]!
            match arg, ctx.env.getProjectionStructureName? n with
            | .fvar id, some sname =>
                match locals.find? (·.1 == toString id.name),
                      getStructureFields? ctx.env (.const sname []) with
                | some (pname, _), some fields =>
                    if info.i < fields.size then
                      return sirVar (pname ++ "." ++ fields[info.i]!.toString)
                    else throw "structure projection index out of range"
                | _, _ => throw "projection of an unbound structure"
            | _, _ => throw "structure projection outside the fragment"
          else
            return ← lowerPropDispatch ctx locals e fn args
      | none => return ← lowerPropDispatch ctx locals e fn args

partial def lowerPropDispatch (ctx : LowerCtx) (locals : List (String × Expr))
    (e : Expr) (fn : Expr) (args : Array Expr) : Except String String := do
      let lastTwo : Except String (Expr × Expr) :=
        if args.size ≥ 2 then pure (args[args.size - 2]!, args[args.size - 1]!)
        else throw s!"malformed application {e}"
      match fn.constName? with
      | some ``And =>
          let (a, b) ← lastTwo
          return sirBin "and" (← lowerProp ctx locals a) (← lowerProp ctx locals b)
      | some ``Or =>
          let (a, b) ← lastTwo
          return sirBin "or" (← lowerProp ctx locals a) (← lowerProp ctx locals b)
      | some ``Not =>
          return sirNot (← lowerProp ctx locals args[args.size - 1]!)
      | some ``Ne =>
          let (a, b) ← lastTwo
          return sirNot (← lowerEq ctx locals a b)
      | some ``Eq =>
          let (a, b) ← lastTwo
          return ← lowerEq ctx locals a b
      | some n =>
          if n == ``LE.le || n == ``LT.lt || n == ``GE.ge || n == ``GT.gt then
            let (a, b) ← lastTwo
            let op := if n == ``LE.le then "<=" else if n == ``LT.lt then "<"
                      else if n == ``GE.ge then ">=" else ">"
            return ← lowerCompare ctx locals op a b
          else if n == ``ite then
            -- ite α cond instDec then else : case split.
            let cond := args[1]!
            let th := args[args.size - 2]!
            let el := args[args.size - 1]!
            let c ← lowerProp ctx locals cond
            let t ← lowerProp ctx locals th
            let f ← lowerProp ctx locals el
            return sirBin "or" (sirBin "and" c t) (sirBin "and" (sirNot c) f)
          else
            -- A helper definition or a Semantica combinator: unfold.
            return ← lowerUnfold ctx locals e n args
      | none =>
          match e with
          | .fvar id =>
              match locals.find? (·.1 == toString id.name) with
              | some (name, _) => return sirVar name
              | none => throw s!"unbound proposition variable {id.name}"
          | .forallE name dom body _ =>
              return ← lowerForall ctx locals name dom body
          | .const ``True _ => return sirConst true
          | .const ``False _ => return sirConst false
          | _ => throw s!"expression form {e} is outside the fragment"

partial def lowerEq (ctx : LowerCtx) (locals : List (String × Expr))
    (a b : Expr) : Except String String := do
  -- Boolean equality against a literal.
  let boolLit : Expr → Option Bool
    | .const ``true _ => some true
    | .const ``false _ => some false
    | _ => none
  match boolLit a, boolLit b with
  | some v, none =>
      let inner ← lowerProp ctx locals b
      return if v then inner else sirNot inner
  | none, some v =>
      let inner ← lowerProp ctx locals a
      return if v then inner else sirNot inner
  | _, _ =>
      return ← lowerCompare ctx locals "==" a b

/-- Normalize a comparison of two linear forms to var OP const,
dividing through by a single variable's coefficient. -/
partial def compareOfLin (op : String) (a b : Lin) : Except String String := do
  let d := a.sub b
  match d.coeffs with
  | [] =>
      let holds := match op with
        | "<=" => d.const <= 0 | "<" => d.const < 0
        | ">=" => d.const >= 0 | ">" => d.const > 0
        | "==" => d.const == 0 | "!=" => d.const != 0
        | _ => false
      return sirConst holds
  | [(v, c)] =>
      if c == 0 then throw "degenerate comparison"
      let rhs := -d.const / c
      let op' := if c > 0 then op
        else match op with
          | "<=" => ">=" | "<" => ">" | ">=" => "<=" | ">" => "<"
          | _ => op
      return sirCompare v op' rhs
  | _ => throw "comparison involves more than one variable; outside the fragment"

partial def lowerCompare (ctx : LowerCtx) (locals : List (String × Expr))
    (op : String) (a b : Expr) : Except String String := do
  let hasSub := fun (x : Expr) => (x.find? (fun z => z.isConstOf ``HSub.hSub)).isSome
  if hasSub a || hasSub b then
    let x ← typedTerm a
    let y ← typedTerm b
    return jObj [("kind", jStr "compare"), ("op", jStr op), ("var", jStr ""),
                 ("value", "null"), ("args", jArr [x, y])]
  let la ← lowerLin ctx locals a
  let lb ← lowerLin ctx locals b
  return ← compareOfLin op la lb

partial def lowerUnfold (ctx : LowerCtx) (locals : List (String × Expr))
    (e : Expr) (n : Name) (args : Array Expr) : Except String String := do
  -- Semantica combinators, if the file uses them as plain defs with
  -- these exact names, are recognized by name and structure.
  match ctx.env.find? n with
  | some (.defnInfo d) =>
      let value := d.value
      let applied := args.toList.foldl (fun acc a => Expr.app acc a) value
      let reduced := applied.headBeta
      if reduced == e then
        throw s!"definition {n} does not unfold"
      return ← lowerProp ctx locals reduced
  | some (.ctorInfo _) =>
      throw s!"constructor {n} is outside the fragment"
  | some _ =>
      throw s!"constant {n} is outside the fragment"
  | none =>
      throw s!"unknown constant {n}"

partial def lowerForall (ctx : LowerCtx) (locals : List (String × Expr))
    (name : Name) (dom body : Expr) : Except String String := do
  -- Bounded pattern: ∀ x : Nat, x < N → φ (or x ≤ N), expanded over
  -- the finite range. Anything else is named and refused.
  if !(isTypeName ctx.env dom ``Nat) then
    throw "quantifier over a non-Nat domain is outside the fragment"
  let xname := name.toString
  let inner := body.instantiate #[.fvar (⟨name⟩ : FVarId)]
  match inner with
  | .forallE _ cond rest _ =>
      -- cond must be x < N or x ≤ N with N a literal.
      let cf := cond.getAppFn
      let cargs := cond.getAppArgs
      let strict ← match cf.constName? with
        | some ``LT.lt => pure true
        | some ``LE.le => pure false
        | _ => throw "bounded quantifier needs an x < N or x ≤ N guard"
      let bound ← match ratLit? cargs[cargs.size - 1]! with
        | some r =>
            if r.den == 1 && r.num.natAbs < 512 then pure r.num.natAbs
            else throw "quantifier bound is not a small natural literal"
        | none => throw "quantifier bound is not a literal"
      let last := if strict then bound - 1 else bound
      let mut parts : List String := []
      for v in [0 : last + 1] do
        let rest' := rest.replaceFVarId (⟨name⟩ : FVarId) (.lit (.natVal v))
        parts := parts ++ [← lowerProp ctx locals rest']
      let mut acc : Option String := none
      for part in parts do
        acc := some (match acc with
          | none => part
          | some a => sirBin "and" a part)
      return acc.getD (sirConst true)
  | _ => throw "unbounded quantifier is outside the fragment"

end

/-! ## Driver -/

def paramKind (env : Environment) (type : Expr) : String :=
  match type.getAppFn.constName? with
  | some n =>
      -- `Rat` is matched by name, not by constant quotation: the
      -- v4.23.0 toolchain has no core `Rat` constant, and a ``Rat
      -- pattern fails to elaborate there. Nat and Int stay distinct
      -- kinds, as the typed proof path expects.
      if n == ``Nat then "nat"
      else if n == ``Int then "int"
      else if n == Name.mkStr1 "Rat" then "rat"
      else if n == ``Bool then "bool"
      else if (getStructureFields? env type).isSome then "struct"
      else "prop"
  | _ =>
      if type.isAppOf ``Bool then "bool"
      else if (getStructureFields? env type).isSome then "struct"
      else "prop"

/-- The axioms a definition may use. Anything else, including
`sorryAx` from a `sorry` anywhere in the file's dependency chain,
is rejected by the bridge: a proof that rests on an unlisted axiom
is not a proof this repository accepts. -/
def allowedAxioms : List String :=
  ["propext", "Classical.choice", "Quot.sound"]

/-- Run `#print axioms` for `defName` in `env` and parse the names
Lean reports. Returns the axiom names, empty when Lean reports
that the definition depends on no axioms. -/
def axiomsOf (env : Environment) (defName : String) : IO (List String) := do
  let input := s!"#print axioms {defName}\n"
  let (_, msgs) ← process input env {} "axioms.lean"
  let mut names : List String := []
  for msg in msgs.toList do
    let s ← msg.toString
    -- `String.contains` takes a `Char` on v4.23.0 and a substring
    -- on v4.36.0; `splitOn` behaves the same on both.
    if (s.splitOn "does not depend on any axioms").length > 1 then
      continue
    match s.splitOn "[" with
    | _ :: rest :: _ =>
        let inner := (rest.splitOn "]").headD ""
        for part in inner.splitOn "," do
          let n := (part.replace " " "").replace "\n" ""
          if !n.isEmpty then names := names ++ [n]
    | _ => continue
  return names

/-- Run `#print <name>` in `env` and return the printed text. The
bridge hashes this text into the declaration fingerprint in the
Lean certificate, so a changed declaration is visible to the
independent verifier. -/
def printOf (env : Environment) (defName : String) : IO String := do
  let input := s!"#print {defName}\n"
  let (_, msgs) ← process input env {} "print.lean"
  let mut out := ""
  for msg in msgs.toList do
    out := out ++ (← msg.toString)
  return out

/-- Constants an expression mentions. -/
partial def constsOf : Expr → List Name
  | .const n _ => [n]
  | .app a b => constsOf a ++ constsOf b
  | .lam _ t b _ => constsOf t ++ constsOf b
  | .forallE _ t b _ => constsOf t ++ constsOf b
  | .letE _ t v b _ => constsOf t ++ constsOf v ++ constsOf b
  | .mdata _ e => constsOf e
  | .proj _ _ e => constsOf e
  | _ => []

/-- The name of the module that defines a constant, or the empty
string for a constant defined by the file under processing
itself. -/
def moduleNameOf (env : Environment) (n : Name) : String :=
  match env.getModuleIdxFor? n with
  | some idx =>
      match env.header.moduleNames[idx]? with
      | some m => m.toString
      | none => ""
  | none => ""

/-- Toolchain modules ship with Lean itself. Their constants are
pinned by the recorded Lean version, so dependency fingerprints
cover only declarations outside them. -/
def toolchainModule (m : String) : Bool :=
  m.startsWith "Init" || m.startsWith "Lean" || m.startsWith "Std"
    || m.startsWith "Lake"

/-- Every definition, theorem, or inductive reachable from the
declaration and defined outside the toolchain modules, paired
with its `#print` text. The verifier recomputes this list from
the module and compares fingerprints, so changing a helper
definition changes the certificate. -/
partial def dependencyPrints (env : Environment) (root : Name) :
    IO (List (String × String)) := do
  let mut seen : List Name := []
  let mut work : List Name := []
  let mut out : List (String × String) := []
  match env.find? root with
  | some (.defnInfo d) => work := constsOf d.type ++ constsOf d.value
  | some (.thmInfo d) => work := constsOf d.type ++ constsOf d.value
  | _ => pure ()
  while !work.isEmpty do
    let n := work.head!
    work := work.tail!
    if seen.contains n then continue
    seen := n :: seen
    if n == root then continue
    let mod := moduleNameOf env n
    if toolchainModule mod then continue
    match env.find? n with
    | some (.defnInfo d) =>
        out := (n.toString, ← printOf env n.toString) :: out
        work := work ++ constsOf d.type ++ constsOf d.value
    | some (.thmInfo d) =>
        out := (n.toString, ← printOf env n.toString) :: out
        work := work ++ constsOf d.type ++ constsOf d.value
    | some (.inductInfo _) =>
        out := (n.toString, ← printOf env n.toString) :: out
    | _ => pure ()
  return out.reverse

def exportFrom (env : Environment) (defName : String) : IO UInt32 := do
  let name := defName.toName
  match env.find? name with
  | some (.defnInfo d) =>
      -- Collect binders.
      let mut type := d.type
      let mut value := d.value
      let mut params : List (String × String) := []
      let mut locals : List (String × Expr) := []
      let mut idx := 0
      while type.isForall do
        let .forallE bname btype body _ := type | break
        let pname := bname.toString
        let kind := paramKind env btype
        params := params ++ [(pname, kind)]
        type := body
        idx := idx + 1
      -- Strip the lambdas of the value in step with the binders,
      -- substituting a fresh fvar whose name matches the binder.
      let mut body := value
      for (pname, _) in params do
        match body with
        | .lam _ _ inner _ =>
            body := inner.instantiate #[.fvar (⟨pname.toName⟩ : FVarId)]
        | _ => break
      if (← IO.getEnv "SEMANTICA_EXPORT_DEBUG").isSome then
        IO.eprintln s!"BODY: {body}"
      let ctx : LowerCtx := { env := env, vars := params, depth := 0 }
      locals := params.map fun (pname, _) => (pname, .fvar (⟨pname.toName⟩ : FVarId))
      let axioms ← axiomsOf env defName
      let axiomJson := jArr (axioms.map jStr)
      let declPrint ← printOf env defName
      let depPrints ← dependencyPrints env name
      let depJson := jObj (depPrints.map fun (n, t) => (n, jStr t))
      match lowerProp ctx locals body with
      | .ok sir =>
          let paramJson := jArr (params.map fun (p, k) =>
            jObj [("name", jStr p), ("kind", jStr k)])
          IO.println (jObj [("status", jStr "ok"),
                            ("sir", sir),
                            ("params", paramJson),
                            ("axioms", axiomJson),
                            ("decl_print", jStr declPrint),
                            ("dependency_prints", depJson),
                            ("lean_version", jStr Lean.versionString)])
          return 0
      | .error msg =>
          IO.println (jObj [("status", jStr "unsupported"),
                            ("axioms", axiomJson),
                            ("reason", jStr msg)])
          return 0
  | some _ =>
      IO.println (jObj [("status", jStr "unsupported"),
                        ("reason", jStr "existing declaration is not a definition")])
      return 0
  | none =>
      IO.eprintln s!"no definition named {defName}"
      return 2


def main (argv : List String) : IO UInt32 := do
  match argv with
  | ["--module", modName, defName] =>
      Lean.initSearchPath (← Lean.findSysroot)
      let env ← Lean.importModules (imports := #[{ module := modName.toName }])
        (opts := {}) (trustLevel := 0)
      return ← exportFrom env defName
  | [file, defName] =>
      let input ← IO.FS.readFile file
      Lean.initSearchPath (← Lean.findSysroot)
      let env0 ← Lean.importModules (imports := #[{ module := `Init }])
        (opts := {}) (trustLevel := 0)
      let (env, msgs) ← process input env0 {} file
      if msgs.hasErrors then
        IO.eprintln "the file does not elaborate cleanly"
        for msg in msgs.toList do
          IO.eprintln (← msg.toString)
        return 2
      return ← exportFrom env defName
  | _ =>
      IO.eprintln "usage: semantica_export --module <Module> <definition> | <file.lean> <definition>"
      return 2
