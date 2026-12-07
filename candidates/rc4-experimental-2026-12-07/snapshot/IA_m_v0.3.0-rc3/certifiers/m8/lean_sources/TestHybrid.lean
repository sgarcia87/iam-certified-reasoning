import HybridAdapter
open Lean
set_option autoImplicit false
set_option maxRecDepth 10000
set_option maxHeartbeats 0

def checkCase (j : Json) : Except String (String × Bool × Bool) := do
  let label ← IAMM8.textField j "label"
  let start ← IAMM8.decimalField j "start"
  let cap ← IAMM8.numericNat (← j.getObjVal? "cap")
  let raw ← IAMM8.textField j "raw"
  let expected ← j.getObjVal? "expected"
  let result := IAMM8.checkHybridText start cap raw
  let pass := match result, expected with
    | .error _, .null => true
    | .ok n, .str v => toString n == v
    | _, _ => false
  pure (label,pass,expected != Json.null)

def runHybridTests : IO Unit := do
  let input ← IO.FS.readFile "hybrid_cases.json"
  let cases ← match (Json.parse input).bind Json.getArr? with
    | .error e => throw (IO.userError e)
    | .ok a => pure a
  let mut good := 0
  let mut positive := 0
  for c in cases do
    match checkCase c with
    | .error e => throw (IO.userError e)
    | .ok (label,pass,pos) =>
      if !pass then throw (IO.userError s!"hybrid test failed at {good}: {label}")
      good := good+1
      if pos then positive := positive+1
  IO.println s!"hybrid regression: {good}/{cases.size}; positive={positive}; negative={good-positive}"

#eval runHybridTests
