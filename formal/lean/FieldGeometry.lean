import Mathlib.Algebra.Field.Basic
import Mathlib.Data.Finset.Card
import Mathlib.Tactic.Ring
import Mathlib.Tactic.FieldSimp
import FormalCore

/-! Concrete collision geometry over a field. Each possible world has ONE
    allowed faulty set; different worlds may have different faulty sets.
    No probability model or numerical tolerance is involved. -/
set_option autoImplicit false
namespace IAMFormal.Geometry

universe u v
variable {F : Type u} [Field F] [DecidableEq F]
variable {Q : Type v} [DecidableEq Q]

def line (s : F) (x : F × F) : F := x.1 + s*x.2

def Matches (s : Q → F) (I E : Finset Q) (x : F × F) (y : Q → F) : Prop :=
  ∀ i ∈ I, i ∉ E → y i = line (s i) x

def equalRows (s : Q → F) (J : Finset Q) (x z : F × F) : Finset Q :=
  J.filter (fun i => line (s i) x = line (s i) z)

def differences (s : Q → F) (J : Finset Q) (x z : F × F) : Finset Q :=
  J \ equalRows s J x z

/-- Two distinct slopes determine an affine line, over any field. -/
theorem equal_on_two (a b : F) (x z : F × F) (hab : a ≠ b)
    (ha : line a x = line a z) (hb : line b x = line b z) : x = z := by
  have hprod : (a-b)*(x.2-z.2) = 0 := by
    calc
      (a-b)*(x.2-z.2) = (line a x-line a z)-(line b x-line b z) := by
        unfold line
        ring
      _ = 0 := by rw [ha, hb]; ring
  have hs : x.2 = z.2 := sub_eq_zero.mp ((mul_eq_zero.mp hprod).resolve_left (sub_ne_zero.mpr hab))
  unfold line at ha
  rw [hs] at ha
  exact Prod.ext (add_right_cancel ha) hs

theorem equalRows_subset (s : Q → F) (J : Finset Q) (x z : F × F) :
    equalRows s J x z ⊆ J := by
  intro i hi
  exact (Finset.mem_filter.mp hi).1

/-- Distinct targets agree on at most one probe. -/
theorem equalRows_card_le_one (s : Q → F) (hs : Function.Injective s)
    (J : Finset Q) (x z : F × F) (hne : x.2 ≠ z.2) :
    (equalRows s J x z).card ≤ 1 := by
  apply Finset.card_le_one.mpr
  intro i hi j hj
  by_contra hij
  have h := equal_on_two (s i) (s j) x z (fun h => hij (hs h))
    (Finset.mem_filter.mp hi).2 (Finset.mem_filter.mp hj).2
  exact hne (congrArg Prod.snd h)

/-- Any discrepancy between two explanations must be covered by one of their
    two faulty sets. -/
theorem differences_subset (s : Q → F) (J E C : Finset Q) (x z : F × F)
    (y : Q → F) (hx : Matches s J E x y) (hz : Matches s J C z y) :
    differences s J x z ⊆ E ∪ C := by
  intro i hi
  have hm := Finset.mem_sdiff.mp hi
  by_contra hn
  have he : i ∉ E := fun h => hn (Finset.mem_union.mpr (Or.inl h))
  have hc : i ∉ C := fun h => hn (Finset.mem_union.mpr (Or.inr h))
  exact hm.2 (Finset.mem_filter.mpr ⟨hm.1, (hx i hm.1 he).symm.trans (hz i hm.1 hc)⟩)

/-- Full six-row identification, independent of which pairs are allowed. -/
theorem six_identifies (s : Q → F) (hs : Function.Injective s)
    (J E C : Finset Q) (x z : F × F) (y : Q → F)
    (hJ : J.card = 6) (hE : E.card ≤ 2) (hC : C.card ≤ 2)
    (hx : Matches s J E x y) (hz : Matches s J C z y) : x.2 = z.2 := by
  by_contra hne
  have h1 := equalRows_card_le_one s hs J x z hne
  have h2 := Finset.card_sdiff_add_card_eq_card (equalRows_subset s J x z)
  have h3 := Finset.card_le_card (differences_subset s J E C x z y hx hz)
  have h4 := Finset.card_union_le E C
  unfold differences at h3
  omega

/-- At five readings every collision exhausts two disjoint two-element faulty
    sets, and the remaining row is the unique common genuine reading. -/
theorem five_collision_partition (s : Q → F) (hs : Function.Injective s)
    (J E C : Finset Q) (x z : F × F) (y : Q → F)
    (hJ : J.card = 5) (hE : E.card ≤ 2) (hC : C.card ≤ 2)
    (hx : Matches s J E x y) (hz : Matches s J C z y) (hne : x.2 ≠ z.2) :
    ∃ g, J = insert g (E ∪ C) ∧ g ∉ E ∪ C ∧ E.card = 2 ∧ C.card = 2 ∧
      Disjoint E C ∧ line (s g) x = line (s g) z ∧
      ∀ i ∈ J, y i = if i ∈ E then line (s i) z else line (s i) x := by
  have ha := equalRows_card_le_one s hs J x z hne
  have hpart : (differences s J x z).card + (equalRows s J x z).card = J.card :=
    Finset.card_sdiff_add_card_eq_card (equalRows_subset s J x z)
  have hsub := differences_subset s J E C x z y hx hz
  have hle := Finset.card_le_card hsub
  have hu := Finset.card_union_le E C
  have huc : (E ∪ C).card = 4 := by omega
  have hac : (equalRows s J x z).card = 1 := by omega
  have hd : differences s J x z = E ∪ C :=
    Finset.eq_of_subset_of_card_le hsub (by omega)
  have he2 : E.card = 2 := by omega
  have hc2 : C.card = 2 := by omega
  have hunion := Finset.card_union_add_card_inter E C
  have hint : (E ∩ C).card = 0 := by omega
  have hdis : Disjoint E C := by
    apply Finset.disjoint_left.mpr
    intro i hi hj
    have hm : i ∈ E ∩ C := Finset.mem_inter.mpr ⟨hi, hj⟩
    rw [Finset.card_eq_zero.mp hint] at hm
    simp at hm
  rcases Finset.card_eq_one.mp hac with ⟨g, hg⟩
  have hgm : g ∈ equalRows s J x z := by rw [hg]; simp
  have hgJ := (Finset.mem_filter.mp hgm).1
  have hgl := (Finset.mem_filter.mp hgm).2
  have hgn : g ∉ E ∪ C := by
    rw [← hd]
    simp [differences, hg]
  have hJ' : J = insert g (E ∪ C) := by
    rw [← hd]
    ext i
    by_cases hig : i = g
    · subst i
      simp [hgJ]
    · simp [differences, hg, hig]
  refine ⟨g, hJ', hgn, he2, hc2, hdis, hgl, ?_⟩
  intro i hi
  by_cases h : i ∈ E
  · rw [if_pos h]
    exact hz i hi (fun hc => Finset.disjoint_left.mp hdis h hc)
  · rw [if_neg h]
    exact hx i hi h

def unitReport (s : Q → F) (g : Q) (E : Finset Q) (i : Q) : F :=
  if i ∈ E then s i - s g else 0

def Collision (s : Q → F) (allowed : Finset Q → Prop) (J : Finset Q) (y : Q → F) : Prop :=
  ∃ x z : F × F, ∃ E C : Finset Q,
    allowed E ∧ allowed C ∧ x.2 ≠ z.2 ∧ Matches s J E x y ∧ Matches s J C z y

def Template (s : Q → F) (allowed : Finset Q → Prop) (J : Finset Q) (y : Q → F) : Prop :=
  ∃ (g : Q) (E C : Finset Q) (x : F × F) (k : F),
    k ≠ 0 ∧ allowed E ∧ allowed C ∧ J = insert g (E ∪ C) ∧ g ∉ E ∪ C ∧
    E.card = 2 ∧ C.card = 2 ∧ Disjoint E C ∧
    ∀ i ∈ J, y i = line (s i) x + k * unitReport s g E i

/-- Exact, universal collision characterization used to generate the finite
    projective catalogue: every collision is a translation and nonzero scale
    of one of the canonical pair partitions, and conversely. -/
theorem collision_iff_template (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hallowed : ∀ E, allowed E → E.card ≤ 2)
    (J : Finset Q) (hJ : J.card = 5) (y : Q → F) :
    Collision s allowed J y ↔ Template s allowed J y := by
  constructor
  · intro h
    rcases h with ⟨x, z, E, C, hE, hC, hne, hx, hz⟩
    rcases five_collision_partition s hs J E C x z y hJ (hallowed E hE)
      (hallowed C hC) hx hz hne with ⟨g, hJ', hgn, he2, hc2, hdis, hg, hy⟩
    refine ⟨g, E, C, x, z.2-x.2, sub_ne_zero.mpr (Ne.symm hne), hE, hC,
      hJ', hgn, he2, hc2, hdis, ?_⟩
    intro i hi
    rw [hy i hi]
    by_cases he : i ∈ E
    · simp only [if_pos he, unitReport]
      calc
        line (s i) z = line (s g) z + (s i-s g)*z.2 := by unfold line; ring
        _ = line (s g) x + (s i-s g)*z.2 := by rw [← hg]
        _ = line (s i) x + (z.2-x.2)*(s i-s g) := by unfold line; ring
    · simp [he, unitReport]
  · intro h
    rcases h with ⟨g, E, C, x, k, hk, hE, hC, hJ', hgn, he2, hc2, hdis, hy⟩
    let z : F × F := (x.1-s g*k, x.2+k)
    have hne : x.2 ≠ z.2 := by
      intro he
      change x.2 = x.2 + k at he
      have hh : k = 0 := by
        calc k = (x.2+k)-x.2 := by ring
             _ = 0 := by rw [← he]; ring
      exact hk hh
    refine ⟨x, z, E, C, hE, hC, hne, ?_, ?_⟩
    · intro i hi he
      rw [hy i hi]
      simp [unitReport, he]
    · intro i hi hc
      rw [hy i hi]
      by_cases he : i ∈ E
      · simp [unitReport, he, z, line] <;> ring
      · have hig : i = g := by
          rw [hJ'] at hi
          simpa [Finset.mem_insert, Finset.mem_union, he, hc] using hi
        subst i
        simp [unitReport, he, z, line] <;> ring

/-- The restriction of a five-row collision to any four of its rows is not
    the genuine reading of any single affine line. This excludes the zero
    residual from every bad projective direction set. -/
theorem four_restriction_not_line (s : Q → F) (hs : Function.Injective s)
    (J I E C : Finset Q) (x z w : F × F) (y : Q → F)
    (hI : I ⊆ J) (h4 : I.card = 4) (hE : E.card ≤ 2) (hC : C.card ≤ 2)
    (hx : Matches s J E x y) (hz : Matches s J C z y) (hne : x.2 ≠ z.2) :
    ¬ (∀ i ∈ I, y i = line (s i) w) := by
  intro hw
  have helper : ∀ (v : F × F) (B : Finset Q), B.card ≤ 2 →
      Matches s J B v y → v.2 = w.2 := by
    intro v B hb hv
    by_contra hneq
    have h1 := equalRows_card_le_one s hs I v w hneq
    have h2 : I \ B ⊆ equalRows s I v w := by
      intro i hi
      have hm := Finset.mem_sdiff.mp hi
      exact Finset.mem_filter.mpr ⟨hm.1, (hv i (hI hm.1) hm.2).symm.trans (hw i hm.1)⟩
    have h3 := Finset.card_le_card h2
    have h5 : I.card ≤ (I \ B).card + B.card := Finset.card_le_card_sdiff_add_card
    omega
  exact hne ((helper x E hE hx).trans (helper z C hC hz).symm)

/-- Nonzero fibers of the projective normalization are surjective in a field. -/
theorem field_normalization_surj (t : F) (ht : t ≠ 0) : ∀ r : F, ∃ w, w/t = r := by
  intro r
  refine ⟨r*t, ?_⟩
  field_simp [ht] <;> ring

#print axioms equal_on_two
#print axioms six_identifies
#print axioms five_collision_partition
#print axioms collision_iff_template
#print axioms four_restriction_not_line
#print axioms field_normalization_surj

end IAMFormal.Geometry
