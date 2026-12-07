import FieldGeometry

/-! This module connects the actual five-row collision geometry to the
    two-dimensional residual directions. It is not a checker of Python code. -/
set_option autoImplicit false
namespace IAMFormal.Geometry

universe u v
variable {F : Type u} [Field F] [DecidableEq F]
variable {Q : Type v} [DecidableEq Q]

def interp (a b u v : F) : F × F :=
  (u - a*((v-u)/(b-a)), (v-u)/(b-a))

theorem interp_left (a b u v : F) : line a (interp a b u v) = u := by
  simp [line, interp] <;> ring

theorem interp_right (a b u v : F) (hab : a ≠ b) : line b (interp a b u v) = v := by
  have hd : b-a ≠ 0 := sub_ne_zero.mpr (Ne.symm hab)
  simp only [line, interp]
  field_simp [hd] <;> ring

def residual (s : Q → F) (a b : Q) (y : Q → F) (i : Q) : F :=
  y i - line (s i) (interp (s a) (s b) (y a) (y b))

theorem residual_left (s : Q → F) (a b : Q) (y : Q → F) : residual s a b y a = 0 := by
  simp [residual, interp_left]

theorem residual_right (s : Q → F) (a b : Q) (y : Q → F) (hab : s a ≠ s b) :
    residual s a b y b = 0 := by
  simp [residual, interp_right _ _ _ _ hab]

theorem residual_decomp (s : Q → F) (a b : Q) (y : Q → F) (i : Q) :
    y i = line (s i) (interp (s a) (s b) (y a) (y b)) + residual s a b y i := by
  unfold residual
  ring

theorem residual_congr (s : Q → F) (a b i : Q) (y z : Q → F)
    (ha : y a = z a) (hb : y b = z b) (hi : y i = z i) :
    residual s a b y i = residual s a b z i := by
  simp [residual, ha, hb, hi]

def affineState (x : F × F) (k : F) (z : F × F) : F × F :=
  (x.1+k*z.1, x.2+k*z.2)

def affineReport (s : Q → F) (x : F × F) (k : F) (y : Q → F) (i : Q) : F :=
  line (s i) x+k*y i

theorem line_affine (a : F) (x z : F × F) (k : F) :
    line a (affineState x k z) = line a x+k*line a z := by
  unfold line affineState
  ring

theorem interp_affine (a b : F) (x : F × F) (k u v : F) (hab : a ≠ b) :
    interp a b (line a x+k*u) (line b x+k*v) = affineState x k (interp a b u v) := by
  apply equal_on_two a b _ _ hab
  · rw [interp_left, line_affine, interp_left]
  · rw [interp_right _ _ _ _ hab, line_affine, interp_right _ _ _ _ hab]

theorem residual_affine (s : Q → F) (a b : Q) (x : F × F) (k : F) (y : Q → F)
    (i : Q) (hab : s a ≠ s b) :
    residual s a b (affineReport s x k y) i = k*residual s a b y i := by
  simp only [residual, affineReport, interp_affine _ _ _ _ _ _ hab, line_affine]
  ring

def direction (a b : F) : Option (Option F) := IAMFormal.ray 0 (fun t w => w/t) a b

theorem direction_none (a b : F) : direction a b = none ↔ a=0 ∧ b=0 := by
  by_cases ha : a=0 <;> by_cases hb : b=0 <;> simp [direction, IAMFormal.ray, ha, hb]

/-- The projective direction is a complete invariant of nonzero scaling,
    including a separate class for the zero vector. -/
theorem direction_eq_scale (a b c d : F) : direction a b = direction c d ↔
    ∃ k : F, k≠0 ∧ c=k*a ∧ d=k*b := by
  constructor
  · intro h
    by_cases ha : a=0
    · by_cases hc : c=0
      · by_cases hb : b=0
        · have hd : d=0 := by
            by_contra hn
            simp [direction, IAMFormal.ray, ha, hb, hc, hn] at h
          exact ⟨1, one_ne_zero, by simp [ha,hc], by simp [hb,hd]⟩
        · have hd : d≠0 := by
            intro hz
            simp [direction, IAMFormal.ray, ha, hb, hc, hz] at h
          refine ⟨d/b, div_ne_zero hd hb, by simp [ha,hc], ?_⟩
          field_simp [hb]
      · by_cases hb : b=0 <;> simp [direction, IAMFormal.ray, ha, hb, hc] at h
    · have hc : c≠0 := by
        intro hz
        by_cases hd : d=0 <;> simp [direction, IAMFormal.ray, ha, hz, hd] at h
      have hr : b/a=d/c := by simpa [direction, IAMFormal.ray, ha, hc] using h
      refine ⟨c/a, div_ne_zero hc ha, ?_, ?_⟩
      · field_simp [ha]
      · calc
          d = (d/c)*c := by field_simp [hc]
          _ = (b/a)*c := by rw [hr]
          _ = (c/a)*b := by simp only [div_eq_mul_inv]; ring
  · rintro ⟨k, hk, hca, hdb⟩
    subst c
    subst d
    by_cases ha : a=0
    · by_cases hb : b=0
      · simp [direction, IAMFormal.ray, ha, hb]
      · simp [direction, IAMFormal.ray, ha, hb, mul_ne_zero hk hb]
    · have hka : k*a≠0 := mul_ne_zero hk ha
      have hratio : (k*b)/(k*a)=b/a := by field_simp [ha,hk] <;> ring
      simp [direction, IAMFormal.ray, ha, hka, hratio]

def four (a b c d : Q) : Finset Q := {a,b,c,d}

theorem mem_four (a b c d i : Q) : i∈four a b c d ↔ i=a ∨ i=b ∨ i=c ∨ i=d := by
  simp [four]

def reportDirection (s : Q → F) (a b c d : Q) (y : Q → F) : Option (Option F) :=
  direction (residual s a b y c) (residual s a b y d)

/-- Equality of residual directions is exactly equality up to an affine-line
    translation and one common nonzero scale, on the four observed rows. -/
theorem four_ray_orbit (s : Q → F) (a b c d : Q) (y r : Q → F)
    (hab : s a ≠ s b) : reportDirection s a b c d y = reportDirection s a b c d r ↔
    ∃ (x : F × F) (k : F), k≠0 ∧ ∀ i∈four a b c d, y i=affineReport s x k r i := by
  constructor
  · intro h
    have hs := (direction_eq_scale (residual s a b r c) (residual s a b r d)
      (residual s a b y c) (residual s a b y d)).1 h.symm
    rcases hs with ⟨k,hk,hc,hd⟩
    let Y := interp (s a) (s b) (y a) (y b)
    let R := interp (s a) (s b) (r a) (r b)
    let x : F × F := (Y.1-k*R.1, Y.2-k*R.2)
    have hx : ∀ i, line (s i) x+k*line (s i) R = line (s i) Y := by
      intro i
      dsimp [x, line]
      ring
    have hres : ∀ i∈four a b c d, residual s a b y i=k*residual s a b r i := by
      intro i hi
      rcases (mem_four a b c d i).1 hi with h1 | h2 | h3 | h4
      · subst i
        simp [residual_left]
      · subst i
        simp [residual_right _ _ _ _ hab]
      · subst i
        exact hc
      · subst i
        exact hd
    refine ⟨x,k,hk,?_⟩
    intro i hi
    have hy := residual_decomp s a b y i
    have hr := residual_decomp s a b r i
    change y i = line (s i) Y+residual s a b y i at hy
    change r i = line (s i) R+residual s a b r i at hr
    change y i = line (s i) x+k*r i
    calc
      y i = line (s i) Y+residual s a b y i := hy
      _ = line (s i) x+k*line (s i) R+k*residual s a b r i := by rw [hx i, hres i hi]
      _ = line (s i) x+k*(line (s i) R+residual s a b r i) := by ring
      _ = line (s i) x+k*r i := by rw [← hr]
  · rintro ⟨x,k,hk,h⟩
    have ha := h a (by simp [four])
    have hb := h b (by simp [four])
    have hc := residual_congr s a b c y (affineReport s x k r) ha hb (h c (by simp [four]))
    have hd := residual_congr s a b d y (affineReport s x k r) ha hb (h d (by simp [four]))
    rw [residual_affine _ _ _ _ _ _ _ hab] at hc hd
    exact ((direction_eq_scale (residual s a b r c) (residual s a b r d)
      (residual s a b y c) (residual s a b y d)).2 ⟨k,hk,hc,hd⟩).symm

def BadDirection (s : Q → F) (allowed : Finset Q → Prop) (J : Finset Q)
    (a b c d : Q) (r : Option F) : Prop :=
  ∃ (g : Q) (E C : Finset Q), allowed E ∧ allowed C ∧
    J=insert g (E∪C) ∧ g∉E∪C ∧ E.card=2 ∧ C.card=2 ∧ Disjoint E C ∧
    reportDirection s a b c d (unitReport s g E) = some r

/-- Exact bridge from the actual observation model to the bad-direction set.
    No unproved identification of collision sets is a premise. -/
theorem collision_extension_iff_direction (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hallowed : ∀ E, allowed E → E.card≤2)
    (J : Finset Q) (hJ : J.card=5) (a b c d : Q) (hab : s a≠s b)
    (hI : four a b c d ⊆ J) (h4 : (four a b c d).card=4) (y : Q → F) :
    (∃ z, (∀ i∈four a b c d, z i=y i) ∧ Collision s allowed J z) ↔
    IAMFormal.Hit 0 (fun t w => w/t) (BadDirection s allowed J a b c d)
      (residual s a b y c) (residual s a b y d) := by
  constructor
  · rintro ⟨z,hzy,hcol⟩
    rcases (collision_iff_template s hs allowed hallowed J hJ z).1 hcol with
      ⟨g,E,C,x,k,hk,hE,hC,hJ',hgn,he2,hc2,hdis,hrep⟩
    have horbit := (four_ray_orbit s a b c d y (unitReport s g E) hab).2
      ⟨x,k,hk,fun i hi => (hzy i hi).symm.trans (hrep i (hI hi))⟩
    have hn : reportDirection s a b c d y ≠ none := by
      intro hn
      have hcd := (direction_none (residual s a b y c) (residual s a b y d)).1 hn
      have hzero : ∀ i∈four a b c d, residual s a b y i=0 := by
        intro i hi
        rcases (mem_four a b c d i).1 hi with ha | hb | hc | hd
        · subst i
          exact residual_left s a b y
        · subst i
          exact residual_right s a b y hab
        · subst i
          exact hcd.1
        · subst i
          exact hcd.2
      have hline : ∀ i∈four a b c d, z i=line (s i) (interp (s a) (s b) (y a) (y b)) := by
        intro i hi
        have hy := residual_decomp s a b y i
        rw [hzero i hi, add_zero] at hy
        exact (hzy i hi).trans hy
      rcases hcol with ⟨u,v,B,D,hB,hD,hne,hu,hv⟩
      exact four_restriction_not_line s hs J (four a b c d) B D u v _ z hI h4
        (hallowed B hB) (hallowed D hD) hu hv hne hline
    cases hr : reportDirection s a b c d (unitReport s g E) with
    | none => exact False.elim (hn (horbit.trans hr))
    | some r =>
      exact ⟨r,horbit.trans hr, g,E,C,hE,hC,hJ',hgn,he2,hc2,hdis,hr⟩
  · rintro ⟨r,hy,g,E,C,hE,hC,hJ',hgn,he2,hc2,hdis,hr⟩
    have heq : reportDirection s a b c d y = reportDirection s a b c d (unitReport s g E) :=
      hy.trans hr.symm
    rcases (four_ray_orbit s a b c d y (unitReport s g E) hab).1 heq with ⟨x,k,hk,hrep⟩
    let z := affineReport s x k (unitReport s g E)
    refine ⟨z,fun i hi => (hrep i hi).symm,?_⟩
    apply (collision_iff_template s hs allowed hallowed J hJ z).2
    exact ⟨g,E,C,x,k,hk,hE,hC,hJ',hgn,he2,hc2,hdis,fun _ _ => rfl⟩

#print axioms direction_eq_scale
#print axioms four_ray_orbit
#print axioms collision_extension_iff_direction

end IAMFormal.Geometry
