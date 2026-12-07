import Portable
open Lean
set_option autoImplicit false
set_option maxRecDepth 10000
set_option maxHeartbeats 0

def testOne (j : Json) : Except String (String × Bool) := do
  let label ← IAMM8.textField j "label"
  let mode ← IAMM8.textField j "mode"
  let start ← IAMM8.textField j "start"
  let cap ← IAMM8.textField j "cap"
  let raw ← IAMM8.textField j "raw"
  let expected ← j.getObjVal? "expected"
  let result := IAMM8.checkText mode start cap raw
  let pass := match result, expected with
    | .error _, .null => true
    | .ok n, .str v => toString n == v
    | _, _ => false
  pure (label,pass)

def runTests : IO Unit := do
  let input ← IO.FS.readFile "cases.json"
  let cases ← match (Json.parse input).bind Json.getArr? with
    | .error e => throw (IO.userError e)
    | .ok a => pure a
  let mut good := 0
  let mut positive := 0
  let mut negative := 0
  for c in cases do
    match testOne c with
    | .error e => throw (IO.userError e)
    | .ok (label,pass) =>
      if !pass then throw (IO.userError s!"test failed at {good}: {label}")
      good := good+1
      match c.getObjVal? "expected" with
      | .ok .null => negative := negative+1
      | _ => positive := positive+1
  IO.println s!"portable regression: {good}/{cases.size}; positive={positive}; negative={negative}"

-- Executable regression, NOT a proof using native evaluation.
#eval runTests
