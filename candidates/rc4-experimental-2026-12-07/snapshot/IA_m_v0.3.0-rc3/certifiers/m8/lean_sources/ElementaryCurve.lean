import ECPPBound
import Mathlib.AlgebraicGeometry.EllipticCurve.Group
import Mathlib.Data.Fintype.Option

/-! A weaker, elementary point-count bound suffices for many ECPP
    certificates. No Hasse theorem or unproved elliptic group law. -/
set_option autoImplicit false
namespace IAMM8
open WeierstrassCurve

def shortCurve {K : Type*} [CommRing K] (a b : K) : WeierstrassCurve K :=
  ⟨0,0,0,a,b⟩

abbrev ShortPoint {K : Type*} [Field K] (a b : K) :=
  (shortCurve a b).toAffine.Point

def coords {K : Type*} [Field K] {a b : K} : ShortPoint a b → Option (K × K)
  | .zero => none
  | @WeierstrassCurve.Affine.Point.some _ _ _ x y _ => some (x,y)

theorem coords_injective {K : Type*} [Field K] (a b : K) :
    Function.Injective (@coords K _ a b) := by
  intro P Q h
  cases P <;> cases Q <;> simp [coords] at h ⊢
  case some.some x y hx x' y' hx' =>
    rcases h with ⟨rfl,rfl⟩
    exact ⟨rfl,rfl⟩

theorem short_eq {K : Type*} [Field K] {a b x y : K}
    (h : (shortCurve a b).toAffine.Nonsingular x y) :
    y^2 = x^3+a*x+b := by
  have he := ((shortCurve a b).toAffine.equation_iff x y).1 h.1
  simpa [shortCurve] using he

theorem two_roots {K : Type*} [Field K] (y z : K) (h : y^2=z^2) :
    y=z ∨ y= -z := by
  have h' : (y-z)*(y+z)=0 := by
    calc
      (y-z)*(y+z)=y^2-z^2 := by ring
      _=0 := by rw [h,sub_self]
  rcases mul_eq_zero.mp h' with hz | hz
  · exact Or.inl (sub_eq_zero.mp hz)
  · right
    calc y=(y+z)-z := by ring
         _= -z := by rw [hz,zero_sub]

noncomputable def chosenRoot {K : Type*} [Field K] (a b x : K) : K := by
  classical
  exact if h : ∃ y : K, y^2=x^3+a*x+b then Classical.choose h else 0

theorem chosenRoot_eq {K : Type*} [Field K] (a b x y : K)
    (hy : y^2=x^3+a*x+b) : chosenRoot a b x ^ 2 = x^3+a*x+b := by
  classical
  unfold chosenRoot
  rw [dif_pos ⟨y,hy⟩]
  exact Classical.choose_spec (show ∃ z : K, z^2=x^3+a*x+b from ⟨y,hy⟩)

noncomputable def pointCode {K : Type*} [Field K] [DecidableEq K]
    (a b : K) (P : ShortPoint a b) : Option (K × Bool) :=
  (coords P).map (fun p => (p.1,decide (p.2=chosenRoot a b p.1)))

theorem pointCode_injective {K : Type*} [Field K] [DecidableEq K] (a b : K) :
    Function.Injective (pointCode a b) := by
  intro P Q h
  cases P with
  | zero =>
    cases Q with
    | zero => rfl
    | some hQ => simp [pointCode,coords] at h
  | @some x y hP =>
    cases Q with
    | zero => simp [pointCode,coords] at h
    | @some z w hQ =>
      have he : (x,decide (y=chosenRoot a b x)) = (z,decide (w=chosenRoot a b z)) := Option.some.inj h
      have heq : x=z := congrArg Prod.fst he
      have hcode := congrArg Prod.snd he
      subst z
      change decide (y=chosenRoot a b x)=decide (w=chosenRoot a b x) at hcode
      have hy := short_eq hP
      have hw := short_eq hQ
      have hc := chosenRoot_eq a b x y hy
      rcases two_roots y (chosenRoot a b x) (hy.trans hc.symm) with h1 | h1
      · have h2 : w=chosenRoot a b x := by
          apply of_decide_eq_true
          simpa [h1] using hcode.symm
        have he : y=w := h1.trans h2.symm
        apply coords_injective a b
        change some (x,y)=some (x,w)
        rw [he]
      · by_cases h2 : w=chosenRoot a b x
        · have h3 : y=chosenRoot a b x := by
            apply of_decide_eq_true
            simpa [h2] using hcode
          have he : y=w := h3.trans h2.symm
          apply coords_injective a b
          change some (x,y)=some (x,w)
          rw [he]
        · have h3 := (two_roots w (chosenRoot a b x) (hw.trans hc.symm)).resolve_left h2
          have he : y=w := h1.trans h3.symm
          apply coords_injective a b
          change some (x,y)=some (x,w)
          rw [he]

/-- Elementary affine point count, valid even without a Hasse estimate. -/
theorem point_bound {K : Type*} [Field K] [DecidableEq K] [Fintype K]
    (a b : K) (q : Nat) (hq : q.Prime)
    (P : ShortPoint a b) (hne : P≠0) (hzero : q • P=0) :
    q≤2*Fintype.card K+1 := by
  classical
  letI : Fintype (ShortPoint a b) :=
    Fintype.ofInjective (pointCode a b) (pointCode_injective a b)
  letI : Fact q.Prime := ⟨hq⟩
  have he : addOrderOf P=q := addOrderOf_eq_prime_iff.mpr ⟨hzero,hne⟩
  have hd : q ∣ Fintype.card (ShortPoint a b) := by
    rw [← he]
    exact addOrderOf_dvd_card
  have hpos : 0 < Fintype.card (ShortPoint a b) := Fintype.card_pos
  have hle := Nat.le_of_dvd hpos hd
  have hc := Fintype.card_le_of_injective (pointCode a b) (pointCode_injective a b)
  rw [Fintype.card_option,Fintype.card_prod,Fintype.card_bool] at hc
  omega

#print axioms coords_injective
#print axioms pointCode_injective
#print axioms point_bound

end IAMM8
