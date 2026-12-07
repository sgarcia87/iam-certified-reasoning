import SafeCurve

/-! A complete primality implication using the elementary point bound.
    This is stricter than ECPP's Hasse bound. No claim is made that every
    ECPP certificate satisfies it. -/
set_option autoImplicit false
namespace IAMM8
open WeierstrassCurve

def orderOK {R : Type*} [CommRing R] [DecidableEq R] [Inv R]
    (a : R) (s q : Nat) (P : Raw R) : Bool :=
  match safeMul a s P with
  | some (some V) => decide (safeMul a q (some V)=some none)
  | _ => false

theorem orderOK_sound {R K : Type*} [CommRing R] [DecidableEq R] [Inv R] [Field K]
    (f : R →+* K) (a : R) (b : K) (s q : Nat) (P : Raw R)
    (U : ShortPoint (f a) b) (hU : coords U=rawMap f P)
    (h : orderOK a s q P=true) :
    s • U≠0 ∧ q • (s • U)=0 := by
  unfold orderOK at h
  cases hR : safeMul a s P with
  | none => simp [hR] at h
  | some V =>
    cases V with
    | none => simp [hR] at h
    | some V =>
      have hQ : safeMul a q (some V)=some none := by simpa [hR] using h
      have hV := safeMul_sound f a b s P (some V) U hU hR
      have hzero := safeMul_sound f a b q (some V) none (s • U) hV hQ
      refine ⟨?_,coords_injective _ _ (by simpa [rawMap,coords,Affine.Point.zero_def] using hzero)⟩
      intro he
      rw [he] at hV
      simp [coords,rawMap,Affine.Point.zero_def] at hV

theorem delta_formula {R : Type*} [CommRing R] (a b : R) :
    (shortCurve a b).Δ = -16*(4*a^3+27*b^2) := by
  simp [shortCurve,WeierstrassCurve.Δ,WeierstrassCurve.b₂,WeierstrassCurve.b₄,
    WeierstrassCurve.b₆,WeierstrassCurve.b₈]
  ring

def stepOK (n q s a x y : Nat) : Bool :=
  let A : ZMod n := a
  let X : ZMod n := x
  let Y : ZMod n := y
  let B := Y^2-X^3-A*X
  let D := (shortCurve A B).Δ
  decide (2≤n ∧ q<n ∧ 4*n<(q-1)^2) &&
    (decide (D*D⁻¹=1) && orderOK A s q (some (X,Y)))

theorem stepOK_sound (n q s a x y : Nat) (hq : q.Prime)
    (h : stepOK n q s a x y=true) : n.Prime := by
  let A : ZMod n := a
  let X : ZMod n := x
  let Y : ZMod n := y
  let B := Y^2-X^3-A*X
  let D := (shortCurve A B).Δ
  change (decide (2≤n ∧ q<n ∧ 4*n<(q-1)^2) &&
    (decide (D*D⁻¹=1) && orderOK A s q (some (X,Y))))=true at h
  simp only [Bool.and_eq_true,decide_eq_true_eq] at h
  obtain ⟨⟨hn,_,hlarge⟩,hD,hord⟩ := h
  by_contra hnprime
  let r := n.minFac
  have hrp : r.Prime := Nat.minFac_prime (by omega)
  have hrn : r ∣ n := Nat.minFac_dvd n
  have hrsq : r^2≤n := Nat.minFac_sq_le_self (by omega) hnprime
  letI : Fact r.Prime := ⟨hrp⟩
  let f := ZMod.castHom hrn (ZMod r)
  have hd : (shortCurve (f A) (f B)).Δ≠0 := by
    have hu := mapped_unit f hD
    have he : f D=(shortCurve (f A) (f B)).Δ := by
      change f ((shortCurve A B).Δ) = _
      rw [delta_formula,delta_formula]
      simp [map_ofNat]
    rw [← he]
    exact hu
  have hp : (shortCurve (f A) (f B)).toAffine.Nonsingular (f X) (f Y) := by
    apply (Affine.equation_iff_nonsingular_of_Δ_ne_zero hd).mp
    rw [Affine.equation_iff]
    simp only [shortCurve,toAffine,zero_mul,add_zero]
    have hb : f B = f Y^2-f X^3-f A*f X := by
      change f (Y^2-X^3-A*X) = _
      simp
    rw [hb]
    ring
  let U : ShortPoint (f A) (f B) := Affine.Point.some hp
  have ho := orderOK_sound f A (f B) s q (some (X,Y)) U rfl hord
  have hb := point_bound (f A) (f B) q hq (s • U) ho.1 ho.2
  rw [ZMod.card r] at hb
  have hqle : q-1 ≤ 2*r := by omega
  have hsq : (q-1)^2 ≤ (2*r)^2 := by
    simpa [pow_two] using Nat.mul_le_mul hqle hqle
  have hrel : (2*r)^2=4*r^2 := by ring
  rw [hrel] at hsq
  omega

inductive HybridCert where
  | pock (c : PrimeCert)
  | curve (n s a x y : Nat) (child : HybridCert)

def HybridCert.number : HybridCert → Nat
  | .pock c => c.number
  | .curve n _ _ _ _ _ => n

def hybridCheck : Nat → HybridCert → Bool
  | 0,_ => false
  | _+1,.pock c => primeCheck 256 c
  | fuel+1,.curve n s a x y child =>
    hybridCheck fuel child && stepOK n child.number s a x y

theorem hybridCheck_sound (fuel : Nat) (c : HybridCert)
    (h : hybridCheck fuel c=true) : c.number.Prime := by
  induction fuel generalizing c with
  | zero => simp [hybridCheck] at h
  | succ fuel ih =>
    cases c with
    | pock c => exact primeCheck_sound 256 c h
    | curve n s a x y child =>
      simp only [hybridCheck,Bool.and_eq_true] at h
      exact stepOK_sound n child.number s a x y (ih child h.1) h.2

def nextHybridOK (fuel start cap n : Nat) (c : HybridCert)
    (ws : List CompositeWitness) : Bool :=
  nextOK (fun m => decide (m=c.number) && hybridCheck fuel c) start cap n ws

theorem nextHybridOK_sound (fuel start cap n : Nat) (c : HybridCert)
    (ws : List CompositeWitness) (h : nextHybridOK fuel start cap n c ws=true) :
    IsNextPrime start n ∧ n-start≤cap := by
  apply nextOK_sound _ _ start cap n ws h
  intro m hm
  simp only [Bool.and_eq_true,decide_eq_true_eq] at hm
  rw [hm.1]
  exact hybridCheck_sound fuel c hm.2

#print axioms orderOK_sound
#print axioms stepOK_sound
#print axioms hybridCheck_sound
#print axioms nextHybridOK_sound

end IAMM8
