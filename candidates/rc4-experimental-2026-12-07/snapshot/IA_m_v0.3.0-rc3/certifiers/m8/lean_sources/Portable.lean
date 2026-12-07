import Pocklington
import Lean.Data.Json

/-! A small executable adapter for M8's existing Pocklington records.
    All arithmetic reaches the formally sound typed checker. The JSON
    parser is Lean's library parser, not a formally verified canonical
    byte parser. Duplicate-key rejection and DoS guarantees are not claimed.
    The gap-only mode never certifies ECPP primality. -/
set_option autoImplicit false
open Lean
namespace IAMM8

def require (ok : Bool) (why : String) : Except String Unit :=
  if ok then pure () else throw why

def decimal (s : String) : Except String Nat := do
  require (decide (0 < s.length ∧ s.length ≤ 617)) "decimal size"
  let some n := s.toNat? | throw "natural decimal expected"
  require (decide (toString n = s ∧ n < 2^2048)) "noncanonical decimal"
  pure n

def decimalField (j : Json) (key : String) : Except String Nat := do
  decimal (← (← j.getObjVal? key).getStr?)

/-- Exact integer tokens only: no rounding, no Boolean conversion. -/
def numericNat (j : Json) : Except String Nat := do
  match j with
  | .num x =>
    require (decide (x.exponent=0 ∧ 0≤x.mantissa)) "integer token required"
    let n := x.mantissa.toNat
    require (decide (n<2^2048)) "integer size"
    pure n
  | _ => throw "integer token required"

def textField (j : Json) (key : String) : Except String String := do
  (← j.getObjVal? key).getStr?

def splitTwos : Nat → Nat → Nat × Nat
  | 0,m => (m,0)
  | fuel+1,m =>
    if 0<m ∧ m%2=0 then
      let (d,s) := splitTwos fuel (m/2)
      (d,s+1)
    else (m,0)

def mrWitness (n a : Nat) : CompositeWitness :=
  let (d,s) := splitTwos 2048 (n-1)
  .mr a d s

def parsePrime : Nat → Json → Except String PrimeCert
  | 0,_ => throw "prime proof depth"
  | fuel+1,j => do
    require (decide ((← textField j "kind")="prime")) "prime proof required"
    let n ← decimalField j "n"
    if n=2 then pure .two else do
      require (decide (2<n)) "invalid prime candidate"
      let fs ← (← j.getObjVal? "factors").getArr?
      require (decide (0<fs.size ∧ fs.size≤2048)) "factor count"
      let mut rows : List (Nat × Nat × PrimeCert) := []
      let mut known := 1
      for f in fs do
        let e ← numericNat (← f.getObjVal? "e")
        let a ← decimalField f "a"
        let child ← parsePrime fuel (← f.getObjVal? "proof")
        let q := child.number
        require (decide (0<e ∧ e≤2048 ∧ 1<q ∧ q<n ∧ e*q.log2≤2048)) "factor size"
        known := known*q^e
        require (decide (known<n)) "factor product size"
        rows := (e,a,child)::rows
      pure (.node n rows.reverse)

def parsePockWitness (n : Nat) (j : Json) : Except String CompositeWitness := do
  require (decide ((← decimalField j "n")=n)) "wrong intermediate integer"
  match ← textField j "kind" with
  | "neither" => pure .neither
  | "divisor" => pure (.divisor (← decimalField j "d"))
  | "mr_composite" => pure (mrWitness n (← decimalField j "a"))
  | _ => throw "unknown witness"

def parseGapWitness (n : Nat) (j : Json) : Except String CompositeWitness := do
  let a ← j.getArr?
  require (decide (a.size=2)) "witness arity"
  let kind ← (← j.getArrVal? 0).getStr?
  let v ← numericNat (← j.getArrVal? 1)
  match kind with
  | "neither" =>
    require (decide (n=v)) "wrong neither witness"
    pure .neither
  | "divisor" => pure (.divisor v)
  | "MR" => pure (mrWitness n v)
  | _ => throw "unknown witness"

def parseEnvelope (start cap : Nat) (j : Json) : Except String (Nat × String × Json) := do
  require (decide (1≤cap ∧ cap≤1000)) "cap outside engineering limit"
  require (decide ((← numericNat (← j.getObjVal? "version"))=1)) "record version"
  require (decide ((← textField j "status")="verified")) "record status"
  let r ← j.getObjVal? "request"
  require (decide ((← decimalField r "start")=start ∧
    (← numericNat (← r.getObjVal? "max_steps"))=cap)) "request mismatch"
  let n ← decimalField j "candidate"
  require (decide (start<n ∧ n-start≤cap)) "candidate range"
  pure (n,← textField j "method",← j.getObjVal? "proof")

def parseWitnesses (start n : Nat) (a : Array Json)
    (decode : Nat → Json → Except String CompositeWitness) :
    Except String (List CompositeWitness) := do
  require (decide (a.size=n-start-1)) "incomplete interval"
  let mut i := start+1
  let mut ws := []
  for w in a do
    ws := (← decode i w)::ws
    i := i+1
  pure ws.reverse

structure PockRecord where
  n : Nat
  cert : PrimeCert
  gap : List CompositeWitness

def decodePock (start cap : Nat) (j : Json) : Except String PockRecord := do
  let (n,method,p) ← parseEnvelope start cap j
  require (decide (method="m8-pocklington" ∨ method="m8-flint-pocklington"))
    "not a Pocklington record"
  require (decide ((← textField p "kind")="next" ∧ (← decimalField p "start")=start))
    "wrong nested request"
  let c ← parsePrime 256 (← p.getObjVal? "prime")
  let ws ← parseWitnesses start n (← (← p.getObjVal? "skipped").getArr?) parsePockWitness
  pure ⟨n,c,ws⟩

def checkPockRecord (start cap : Nat) (j : Json) : Except String Nat :=
  match decodePock start cap j with
  | .error e => .error e
  | .ok r =>
    if nextPockOK 256 start cap r.n r.cert r.gap = true then .ok r.n
    else .error "typed certificate rejected"

theorem checkPockRecord_sound (start cap n : Nat) (j : Json)
    (h : checkPockRecord start cap j = .ok n) :
    IsNextPrime start n ∧ n-start≤cap := by
  cases hd : decodePock start cap j with
  | error e => simp [checkPockRecord,hd] at h
  | ok r =>
    by_cases hc : nextPockOK 256 start cap r.n r.cert r.gap=true
    · simp [checkPockRecord,hd,hc] at h
      rw [← h]
      exact nextPockOK_sound 256 start cap r.n r.cert r.gap hc
    · simp [checkPockRecord,hd,hc] at h

def gapBoundOK (start cap n : Nat) (ws : List CompositeWitness) : Bool :=
  decide (start<n ∧ n-start≤cap ∧ ws.length=n-start-1) && gapOK (start+1) ws

theorem gapBoundOK_sound (start cap n : Nat) (ws : List CompositeWitness)
    (h : gapBoundOK start cap n ws=true) :
    start<n ∧ n-start≤cap ∧ ∀ j, start<j → j<n → ¬ j.Prime := by
  simp only [gapBoundOK,Bool.and_eq_true,decide_eq_true_eq] at h
  refine ⟨h.1.1,h.1.2.1,?_⟩
  intro j hj hn
  apply gapOK_sound ws (start+1) h.2 j
  · omega
  · have := h.1.2.2
    omega

def decodeGap (start cap : Nat) (j : Json) : Except String (Nat × List CompositeWitness) := do
  let (n,method,p) ← parseEnvelope start cap j
  require (decide (method="pari-ecpp")) "not an ECPP record"
  let ws ← parseWitnesses start n (← (← p.getObjVal? "skipped").getArr?) parseGapWitness
  pure (n,ws)

def checkGapRecord (start cap : Nat) (j : Json) : Except String Nat :=
  match decodeGap start cap j with
  | .error e => .error e
  | .ok (n,ws) =>
    if gapBoundOK start cap n ws = true then .ok n
    else .error "gap rejected"

theorem checkGapRecord_sound (start cap n : Nat) (j : Json)
    (h : checkGapRecord start cap j = .ok n) :
    start<n ∧ n-start≤cap ∧ ∀ (i : Nat), start < i → i < n → ¬ i.Prime := by
  cases hd : decodeGap start cap j with
  | error e => simp [checkGapRecord,hd] at h
  | ok v =>
    obtain ⟨m,ws⟩ := v
    by_cases hc : gapBoundOK start cap m ws=true
    · simp [checkGapRecord,hd,hc] at h
      rw [← h]
      exact gapBoundOK_sound start cap m ws hc
    · simp [checkGapRecord,hd,hc] at h

/-- The CLI adapter returns only the mathematical result it has checked.
    "gap" is deliberately not a certificate of the candidate's primality. -/
def checkText (mode start cap raw : String) : Except String Nat := do
  require (decide (raw.utf8ByteSize≤4000000)) "input too large"
  let s ← decimal start
  let k ← decimal cap
  let j ← Json.parse raw
  if mode="next" then checkPockRecord s k j
  else if mode="gap" then checkGapRecord s k j
  else throw "unsupported mode"

#print axioms checkPockRecord_sound
#print axioms gapBoundOK_sound
#print axioms checkGapRecord_sound

end IAMM8

def main (args : List String) : IO UInt32 := do
  match args with
  | [mode,start,cap,file] =>
    let raw ← IO.FS.readFile file
    match IAMM8.checkText mode start cap raw with
    | .error e =>
      IO.eprintln e
      return 1
    | .ok n =>
      if mode="next" then IO.println s!"next_prime_verified {n}"
      else IO.println s!"gap_only_verified {n} (candidate primality not checked)"
      return 0
  | _ =>
    IO.eprintln "usage: next|gap start cap file.json"
    return 2
