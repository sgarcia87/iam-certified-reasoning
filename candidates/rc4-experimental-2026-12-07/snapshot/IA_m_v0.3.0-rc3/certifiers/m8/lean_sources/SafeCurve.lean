import ElementaryCurve

/-! Conservative affine arithmetic over composite moduli.
    Failure and the point at infinity are distinct constructors.
    An inverse is accepted ONLY after multiplication yields one. -/
set_option autoImplicit false
namespace IAMM8
open WeierstrassCurve

abbrev Raw (R : Type*) := Option (R × R)

def rawMap {R K : Type*} [CommRing R] [CommRing K] (f : R →+* K) (P : Raw R) : Raw K :=
  P.map (fun p => (f p.1,f p.2))

def finish {R : Type*} [CommRing R] [DecidableEq R] [Inv R]
    (x y z num den : R) : Option (Raw R) :=
  if den*den⁻¹=1 then
    let l := num*den⁻¹
    let X := l^2-x-z
    some (some (X,l*(x-X)-y))
  else none

def safeAdd {R : Type*} [CommRing R] [DecidableEq R] [Inv R]
    (a : R) : Raw R → Raw R → Option (Raw R)
  | none,Q => some Q
  | P,none => some P
  | some (x,y),some (z,w) =>
    if x=z then
      if y+w=0 then some none
      else if y=w then finish x y z (3*x^2+a) (2*y)
      else none
    else finish x y z (y-w) (x-z)

section Reduction
variable {R K : Type*} [CommRing R] [DecidableEq R] [Inv R] [Field K]
variable (f : R →+* K)

theorem mapped_unit {d : R} (h : d*d⁻¹=1) : f d ≠ 0 := by
  intro hn
  have he := congrArg f h
  simp [hn] at he

theorem finish_sound (x y z num den : R) (T : Raw R)
    (h : finish x y z num den=some T) :
    f den≠0 ∧ rawMap f T =
      some ((f num/f den)^2-f x-f z,
        (f num/f den)*(f x-((f num/f den)^2-f x-f z))-f y) := by
  unfold finish at h
  split at h
  · rename_i hu
    have hd := mapped_unit f hu
    have hh : f den * f (den⁻¹)=1 := by simpa using congrArg f hu
    have hl : f (num*den⁻¹)=f num/f den := by
      rw [map_mul,eq_div_iff hd]
      calc
        f num*f (den⁻¹)*f den = f num*(f den*f (den⁻¹)) := by ring
        _=f num := by rw [hh,mul_one]
    injection h with he
    subst T
    exact ⟨hd,by simp [rawMap,map_sub,map_mul,map_pow,hl]⟩
  · contradiction

/-- The actual field addition formula, expressed on coordinate pairs. -/
theorem point_add_formula (a b x y z w l : K)
    (hp : (shortCurve a b).toAffine.Nonsingular x y)
    (hq : (shortCurve a b).toAffine.Nonsingular z w)
    (hn : ¬(x=z ∧ y=(shortCurve a b).toAffine.negY z w))
    (hl : (shortCurve a b).toAffine.slope x z y w=l) :
    coords (Affine.Point.some hp + Affine.Point.some hq) =
      some (l^2-x-z,l*(x-(l^2-x-z))-y) := by
  rw [Affine.Point.add_some hn]
  simp only [coords]
  rw [hl]
  simp [shortCurve,Affine.addX,Affine.addY,Affine.negY] <;> ring

theorem safeAdd_sound (a : R) (b : K) (P Q T : Raw R)
    (U V : ShortPoint (f a) b)
    (hU : coords U=rawMap f P) (hV : coords V=rawMap f Q)
    (h : safeAdd a P Q=some T) :
    coords (U+V)=rawMap f T := by
  cases P with
  | none =>
    have hu : U=0 := coords_injective _ _ (by simpa [rawMap,coords,Affine.Point.zero_def] using hU)
    subst U
    simp [safeAdd] at h
    subst T
    simpa using hV
  | some P =>
    rcases P with ⟨x,y⟩
    cases Q with
    | none =>
      have hv : V=0 := coords_injective _ _ (by simpa [rawMap,coords,Affine.Point.zero_def] using hV)
      subst V
      simp [safeAdd] at h
      subst T
      simpa using hU
    | some Q =>
      rcases Q with ⟨z,w⟩
      cases U with
      | zero => simp [coords,rawMap] at hU
      | @some x' y' hp =>
        have he : x'=f x ∧ y'=f y := by simpa [coords,rawMap] using hU
        obtain ⟨hx',hy'⟩ := he
        subst x'
        subst y'
        cases V with
        | zero => simp [coords,rawMap] at hV
        | @some z' w' hq =>
          have he : z'=f z ∧ w'=f w := by simpa [coords,rawMap] using hV
          obtain ⟨hz',hw'⟩ := he
          subst z'
          subst w'
          by_cases hx : x=z
          · subst z
            by_cases hz : y+w=0
            · have hneg : f y=(shortCurve (f a) b).toAffine.negY (f x) (f w) := by
                have hh := congrArg f hz
                simp only [map_add,map_zero] at hh
                simp [shortCurve,Affine.negY]
                linear_combination hh
              have hh : T=none := by simpa [safeAdd,hz] using h.symm
              subst T
              rw [Affine.Point.add_of_Y_eq rfl hneg]
              rfl
            · by_cases hy : y=w
              · subst w
                have hfin : finish x y x (3*x^2+a) (2*y)=some T := by
                  simpa [safeAdd,hz] using h
                obtain ⟨hd,ht⟩ := finish_sound f _ _ _ _ _ T hfin
                have hneg : f y ≠ (shortCurve (f a) b).toAffine.negY (f x) (f y) := by
                  intro he
                  apply hd
                  simp [shortCurve,Affine.negY] at he
                  simp only [map_mul,map_ofNat]
                  linear_combination he
                have hl : (shortCurve (f a) b).toAffine.slope (f x) (f x) (f y) (f y)
                    = f (3*x^2+a)/f (2*y) := by
                  rw [Affine.slope_of_Y_ne rfl hneg]
                  simp [shortCurve,Affine.negY,map_ofNat]
                  congr 1 <;> ring
                exact (point_add_formula _ _ _ _ _ _ _ hp hq (fun he => hneg he.2) hl).trans ht.symm
              · simp [safeAdd,hz,hy] at h
          · have hfin : finish x y z (y-w) (x-z)=some T := by simpa [safeAdd,hx] using h
            obtain ⟨hd,ht⟩ := finish_sound f _ _ _ _ _ T hfin
            have hne : f x≠f z := by
              intro he
              exact hd (by simp [he])
            have hl : (shortCurve (f a) b).toAffine.slope (f x) (f z) (f y) (f w)
                = f (y-w)/f (x-z) := by rw [Affine.slope_of_X_ne hne,map_sub,map_sub]
            exact (point_add_formula _ _ _ _ _ _ _ hp hq (fun he => hne he.1) hl).trans ht.symm

/-- A successful binary multiplication commutes with reduction to every
    field to which the modular ring maps. -/
def safeMul {R : Type*} [CommRing R] [DecidableEq R] [Inv R]
    (a : R) (k : Nat) (P : Raw R) : Option (Raw R) :=
  if h : k=0 then some none
  else do
    let H ← safeMul a (k/2) P
    let D ← safeAdd a H H
    if k%2=0 then pure D else safeAdd a D P
termination_by k
decreasing_by omega

theorem safeMul_sound (a : R) (b : K) (k : Nat) (P T : Raw R)
    (U : ShortPoint (f a) b) (hU : coords U=rawMap f P)
    (h : safeMul a k P=some T) :
    coords (k • U)=rawMap f T := by
  induction k using Nat.strong_induction_on generalizing T with
  | h k ih =>
    rw [safeMul] at h
    by_cases hz : k=0
    · subst k
      simp at h
      subst T
      rfl
    · simp only [dif_neg hz] at h
      cases hh : safeMul a (k/2) P with
      | none => simp [hh] at h
      | some H =>
        have hH := ih (k/2) (by omega) H hh
        cases hd : safeAdd a H H with
        | none => simp [hh,hd] at h
        | some D =>
          have hD := safeAdd_sound f a b H H D ((k/2) • U) ((k/2) • U) hH hH hd
          simp only [hh,hd,Option.bind_some] at h
          by_cases he : k%2=0
          · have heq : T = D := by
              have h' : some D = some T := by simpa [he,hd] using h
              exact Option.some.inj h'.symm
            subst T
            have hk : k/2+k/2=k := by omega
            rw [← add_nsmul, hk] at hD
            exact hD
          · have hf : safeAdd a D P=some T := by simpa [he,hd] using h
            have hT := safeAdd_sound f a b D P T (((k/2) • U)+((k/2) • U)) U hD hU hf
            have hk : k/2+k/2+1=k := by omega
            rw [← add_nsmul, ← succ_nsmul, hk] at hT
            exact hT
end Reduction

#print axioms finish_sound
#print axioms safeAdd_sound
#print axioms safeMul_sound

end IAMM8
