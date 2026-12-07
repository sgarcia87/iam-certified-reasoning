import HybridCurve
import Portable

/-! Adapter for normalized hybrid certificates. The independent Python
    converter is an untrusted proposer; acceptance uses Lean's checker. -/
set_option autoImplicit false
open Lean
namespace IAMM8

structure HybridRecord where
  n : Nat
  cert : HybridCert
  gap : List CompositeWitness

def arrayDecimal (j : Json) (i : Nat) : Except String Nat := do
  decimal (← (← j.getArrVal? i).getStr?)

def decodeHybrid (start cap : Nat) (j : Json) : Except String HybridRecord := do
  require (decide (1≤cap ∧ cap≤1000)) "cap outside engineering limit"
  require (decide ((← decimalField j "start")=start ∧
    (← numericNat (← j.getObjVal? "cap"))=cap)) "request mismatch"
  let n ← decimalField j "candidate"
  require (decide (start<n ∧ n-start≤cap)) "candidate range"
  let arr ← (← j.getObjVal? "steps").getArr?
  require (decide (arr.size≤512)) "elliptic chain length"
  let mut c := HybridCert.pock (← parsePrime 256 (← j.getObjVal? "terminal"))
  for row in arr.toList.reverse do
    let a ← row.getArr?
    require (decide (a.size=5)) "elliptic row arity"
    let N ← arrayDecimal row 0
    let s ← arrayDecimal row 1
    let A ← arrayDecimal row 2
    let x ← arrayDecimal row 3
    let y ← arrayDecimal row 4
    require (decide (A<N ∧ x<N ∧ y<N)) "noncanonical coordinates"
    c := HybridCert.curve N s A x y c
  let ws ← parseWitnesses start n (← (← j.getObjVal? "skipped").getArr?) parseGapWitness
  pure ⟨n,c,ws⟩

def checkHybridRecord (start cap : Nat) (j : Json) : Except String Nat :=
  match decodeHybrid start cap j with
  | .error e => .error e
  | .ok r =>
    if nextHybridOK 513 start cap r.n r.cert r.gap = true then .ok r.n
    else .error "typed hybrid certificate rejected"

theorem checkHybridRecord_sound (start cap n : Nat) (j : Json)
    (h : checkHybridRecord start cap j = .ok n) :
    IsNextPrime start n ∧ n-start≤cap := by
  cases hd : decodeHybrid start cap j with
  | error e => simp [checkHybridRecord,hd] at h
  | ok r =>
    by_cases hc : nextHybridOK 513 start cap r.n r.cert r.gap=true
    · simp [checkHybridRecord,hd,hc] at h
      rw [← h]
      exact nextHybridOK_sound 513 start cap r.n r.cert r.gap hc
    · simp [checkHybridRecord,hd,hc] at h

def checkHybridText (start cap : Nat) (raw : String) : Except String Nat :=
  if raw.utf8ByteSize≤4000000 then
    match Json.parse raw with
    | .error e => .error e
    | .ok j => checkHybridRecord start cap j
  else .error "input too large"

theorem checkHybridText_sound (start cap n : Nat) (raw : String)
    (h : checkHybridText start cap raw = .ok n) :
    IsNextPrime start n ∧ n-start≤cap := by
  unfold checkHybridText at h
  by_cases hs : raw.utf8ByteSize≤4000000
  · cases hp : Json.parse raw with
    | error e => simp [hs,hp] at h
    | ok j =>
      have hh : checkHybridRecord start cap j=.ok n := by simpa [hs,hp] using h
      exact checkHybridRecord_sound start cap n j hh
  · simp [hs] at h

def runHybridEnv : IO Unit := do
  let some f ← IO.getEnv "IAMM8_RECORD" | throw (IO.userError "IAMM8_RECORD required")
  let some s ← IO.getEnv "IAMM8_START" | throw (IO.userError "IAMM8_START required")
  let some c ← IO.getEnv "IAMM8_CAP" | throw (IO.userError "IAMM8_CAP required")
  let raw ← IO.FS.readFile f
  let r := do
    let start ← decimal s
    let cap ← decimal c
    checkHybridText start cap raw
  match r with
  | .ok n => IO.println s!"next_prime_verified {n}"
  | .error e => throw (IO.userError e)

#print axioms checkHybridRecord_sound
#print axioms checkHybridText_sound

end IAMM8
