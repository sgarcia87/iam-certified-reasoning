import ResidualGeometry
import Mathlib.Data.Fintype.Card

/-! Exact-depth and at-most-depth observation games over labelled probes.
    Unobserved report coordinates carry no information. -/
set_option autoImplicit false
namespace IAMFormal.Geometry

universe u v
variable {F : Type u} [Field F] [DecidableEq F]
variable {Q : Type v} [DecidableEq Q]

def Agree (I : Finset Q) (y z : Q → F) : Prop :=
  ∀ i ∈ I, y i = z i

theorem agree_refl (I : Finset Q) (y : Q → F) : Agree I y y :=
  fun _ _ => rfl

theorem agree_symm {I : Finset Q} {y z : Q → F} (h : Agree I y z) :
    Agree I z y := fun i hi => (h i hi).symm

theorem agree_trans {I : Finset Q} {y z w : Q → F}
    (h : Agree I y z) (h' : Agree I z w) : Agree I y w :=
  fun i hi => (h i hi).trans (h' i hi)

theorem agree_subset {I J : Finset Q} {y z : Q → F}
    (hIJ : I ⊆ J) (h : Agree J y z) : Agree I y z :=
  fun i hi => h i (hIJ hi)

theorem collision_congr (s : Q → F) (allowed : Finset Q → Prop)
    (I : Finset Q) (y z : Q → F) (h : Agree I y z) :
    Collision s allowed I y ↔ Collision s allowed I z := by
  constructor
  · rintro ⟨x,w,E,C,hE,hC,hne,hx,hw⟩
    exact ⟨x,w,E,C,hE,hC,hne,fun i hi he => (h i hi).symm.trans (hx i hi he),
      fun i hi hc => (h i hi).symm.trans (hw i hi hc)⟩
  · rintro ⟨x,w,E,C,hE,hC,hne,hx,hw⟩
    exact ⟨x,w,E,C,hE,hC,hne,fun i hi he => (h i hi).trans (hx i hi he),
      fun i hi hc => (h i hi).trans (hw i hi hc)⟩

theorem collision_restrict (s : Q → F) (allowed : Finset Q → Prop)
    {I J : Finset Q} (hIJ : I ⊆ J) {y z : Q → F} (h : Agree I y z)
    (hc : Collision s allowed J z) : Collision s allowed I y := by
  rcases hc with ⟨x,w,E,C,hE,hC,hne,hx,hw⟩
  exact ⟨x,w,E,C,hE,hC,hne,fun i hi he => (h i hi).trans (hx i (hIJ hi) he),
    fun i hi hf => (h i hi).trans (hw i (hIJ hi) hf)⟩

def Exact (s : Q → F) (allowed : Finset Q → Prop) :
    Nat → Finset Q → (Q → F) → Prop
  | 0, I, y => ¬ Collision s allowed I y
  | k+1, I, y => ∃ q, q ∉ I ∧
      ∀ z, Agree I y z → Exact s allowed k (insert q I) z

def readingGame (s : Q → F) (allowed : Finset Q → Prop) :
    IAMFormal.Game (Finset Q × (Q → F)) Q (Q → F) where
  terminal := fun h => ¬ Collision s allowed h.1 h.2
  available := fun h q => q ∉ h.1
  possible := fun h _ z => Agree h.1 h.2 z
  advance := fun h q z => (insert q h.1,z)

theorem exact_congr (s : Q → F) (allowed : Finset Q → Prop) (k : Nat)
    (I : Finset Q) (y z : Q → F) (h : Agree I y z) :
    Exact s allowed k I y ↔ Exact s allowed k I z := by
  cases k with
  | zero => exact not_congr (collision_congr s allowed I y z h)
  | succ k =>
    constructor
    · rintro ⟨q,hq,hw⟩
      exact ⟨q,hq,fun w hz => hw w (agree_trans h hz)⟩
    · rintro ⟨q,hq,hw⟩
      exact ⟨q,hq,fun w hy => hw w (agree_trans (agree_symm h) hy)⟩

theorem exact_to_wins (s : Q → F) (allowed : Finset Q → Prop) (k : Nat) :
    ∀ I y, Exact s allowed k I y → IAMFormal.Wins (readingGame s allowed) k (I,y) := by
  induction k with
  | zero => intro I y h; exact h
  | succ k ih =>
    intro I y h
    rcases h with ⟨q,hq,hw⟩
    exact Or.inr ⟨q,hq,fun z hz => ih _ _ (hw z hz)⟩

section Finite
variable [Fintype Q]

theorem unused_exists (I : Finset Q) (h : I.card < Fintype.card Q) :
    ∃ q : Q, q ∉ I := by
  classical
  by_contra hn
  have hall : ∀ q : Q, q ∈ I := by
    intro q
    by_contra hq
    exact hn ⟨q,hq⟩
  have he : I = Finset.univ := by
    ext q
    simp [hall q]
  rw [he,Finset.card_univ] at h
  exact (Nat.lt_irrefl _ h)

theorem terminal_pad (s : Q → F) (allowed : Finset Q → Prop) (k : Nat) :
    ∀ (I : Finset Q) (y : Q → F), I.card+k ≤ Fintype.card Q →
      (¬ Collision s allowed I y) → Exact s allowed k I y := by
  induction k with
  | zero => intro I y _ h; exact h
  | succ k ih =>
    intro I y hc h
    obtain ⟨q,hq⟩ := unused_exists I (by omega)
    refine ⟨q,hq,?_⟩
    intro z hz
    apply ih
    · rw [Finset.card_insert_of_not_mem hq]
      omega
    · intro hcol
      exact h (collision_restrict s allowed (Finset.subset_insert q I) hz hcol)

/-- Stopping early does not improve the decision problem when there is
    enough unused capacity to pad the strategy with further readings. -/
theorem wins_iff_exact (s : Q → F) (allowed : Finset Q → Prop) (k : Nat) :
    ∀ (I : Finset Q) (y : Q → F), I.card+k ≤ Fintype.card Q →
      (IAMFormal.Wins (readingGame s allowed) k (I,y) ↔ Exact s allowed k I y) := by
  induction k with
  | zero => intro I y _; rfl
  | succ k ih =>
    intro I y hc
    constructor
    · intro hw
      rcases hw with ht | ⟨q,hq,h⟩
      · exact terminal_pad s allowed (k+1) I y hc ht
      · change q ∉ I at hq
        refine ⟨q,hq,?_⟩
        intro z hz
        apply (ih (insert q I) z (by rw [Finset.card_insert_of_not_mem hq]; omega)).1
        exact h z hz
    · exact exact_to_wins s allowed (k+1) I y

end Finite

def shift (s : Q → F) (x : F × F) (y : Q → F) : Q → F :=
  fun i => y i + line (s i) x

def negState (x : F × F) : F × F := (-x.1,-x.2)

theorem shift_inverse (s : Q → F) (x : F × F) (y : Q → F) :
    shift s x (shift s (negState x) y) = y := by
  funext i
  simp only [shift,negState,line]
  ring

theorem shift_agree (s : Q → F) (x : F × F) {I : Finset Q} {y z : Q → F}
    (h : Agree I y z) : Agree I (shift s x y) (shift s x z) := by
  intro i hi
  simp only [shift,h i hi]

theorem collision_shift_forward (s : Q → F) (allowed : Finset Q → Prop)
    (I : Finset Q) (x : F × F) (y : Q → F)
    (hc : Collision s allowed I y) : Collision s allowed I (shift s x y) := by
  rcases hc with ⟨u,v,E,C,hE,hC,hne,hu,hv⟩
  refine ⟨(u.1+x.1,u.2+x.2),(v.1+x.1,v.2+x.2),E,C,hE,hC,?_,?_,?_⟩
  · intro h
    exact hne (add_right_cancel h)
  · intro i hi he
    simp only [shift,hu i hi he,line]
    ring
  · intro i hi hc
    simp only [shift,hv i hi hc,line]
    ring

theorem collision_shift (s : Q → F) (allowed : Finset Q → Prop)
    (I : Finset Q) (x : F × F) (y : Q → F) :
    Collision s allowed I (shift s x y) ↔ Collision s allowed I y := by
  constructor
  · intro h
    have hh := collision_shift_forward s allowed I (negState x) (shift s x y) h
    have he : shift s (negState x) (shift s x y) = y := by
      funext i
      simp only [shift,negState,line]
      ring
    rw [he] at hh
    exact hh
  · exact collision_shift_forward s allowed I x y

theorem exact_shift (s : Q → F) (allowed : Finset Q → Prop) (k : Nat) :
    ∀ I (x : F × F) y, Exact s allowed k I (shift s x y) ↔ Exact s allowed k I y := by
  induction k with
  | zero =>
    intro I x y
    exact not_congr (collision_shift s allowed I x y)
  | succ k ih =>
    intro I x y
    constructor
    · rintro ⟨q,hq,hw⟩
      refine ⟨q,hq,?_⟩
      intro z hz
      exact (ih _ x z).1 (hw _ (shift_agree s x hz))
    · rintro ⟨q,hq,hw⟩
      refine ⟨q,hq,?_⟩
      intro z hz
      have ha : Agree I y (shift s (negState x) z) := by
        intro i hi
        have h := hz i hi
        simp only [shift,negState,line] at h ⊢
        rw [← h]
        ring
      have hh := (ih _ x _).2 (hw _ ha)
      rw [shift_inverse] at hh
      exact hh

def zeros : Q → F := fun _ => 0

def pair (a b : Q) : Finset Q := {a,b}

theorem pair_normalization (s : Q → F) (allowed : Finset Q → Prop)
    (k : Nat) (a b : Q) (hab : s a ≠ s b) (y : Q → F) :
    Exact s allowed k (pair a b) y ↔ Exact s allowed k (pair a b) zeros := by
  let x := interp (s a) (s b) (y a) (y b)
  have he : Agree (pair a b) y (shift s x zeros) := by
    intro i hi
    have h : i=a ∨ i=b := by simpa [pair] using hi
    rcases h with h | h
    · subst i
      simp [shift,zeros,x,interp_left]
    · subst i
      simp [shift,zeros,x,interp_right _ _ _ _ hab]
  exact (exact_congr s allowed k _ _ _ he).trans (exact_shift s allowed k _ x zeros)

/-- A single canonical zero-response branch for a fixed first pair suffices
    to characterize the entire exact-depth problem. The first pair can be
    selected before receiving either answer. -/
theorem first_pair_reduction (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (k : Nat) :
    Exact s allowed (k+2) ∅ zeros ↔
      ∃ a b : Q, a ≠ b ∧ Exact s allowed k (pair a b) zeros := by
  constructor
  · rintro ⟨a,_,h⟩
    obtain ⟨b,hb,hb'⟩ := h zeros (by simp [Agree])
    have hn : a ≠ b := by
      intro e
      subst b
      exact hb (by simp)
    refine ⟨a,b,hn,?_⟩
    have hw := hb' zeros (agree_refl _ _)
    have he : insert b (insert a (∅ : Finset Q)) = pair a b := by
      ext i
      simp [pair,or_comm]
    rw [he] at hw
    exact hw
  · rintro ⟨a,b,hab,h⟩
    have hs' : s a ≠ s b := fun he => hab (hs he)
    refine ⟨a,by simp,?_⟩
    intro y _
    refine ⟨b,by simpa using Ne.symm hab,?_⟩
    intro z _
    have he : insert b (insert a (∅ : Finset Q)) = pair a b := by
      ext i
      simp [pair,or_comm]
    rw [he]
    exact (pair_normalization s allowed k a b hs' z).2 h

#print axioms wins_iff_exact
#print axioms collision_shift
#print axioms exact_shift
#print axioms first_pair_reduction

end IAMFormal.Geometry
