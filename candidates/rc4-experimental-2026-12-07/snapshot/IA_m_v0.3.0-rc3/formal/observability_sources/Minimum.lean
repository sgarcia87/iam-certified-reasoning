import ProjectiveCriterion
import Mathlib.Data.Fintype.Fin

/-! Lower bound of four readings for three disjoint mandatory source pairs.
    All field arguments are universal; the finite six-label coverage lemma
    is checked by Lean's ordinary kernel reduction (not native_decide). -/
set_option autoImplicit false
namespace IAMFormal.Geometry

universe u v
variable {F : Type u} [Field F] [DecidableEq F]
variable {Q : Type v} [DecidableEq Q]

def sourcePairs : Finset (Finset (Fin 6)) :=
  {pair 0 1,pair 2 3,pair 4 5}

set_option maxRecDepth 10000 in
set_option maxHeartbeats 0 in
theorem triple_split :
    ∀ a b c : Fin 6, a≠b → c∉pair a b →
      (∃ i j g : Fin 6, pair i j ∈ sourcePairs ∧
        triple a b c = insert g (pair i j) ∧ g∉pair i j) ∨
      (∀ d : Fin 6, d∉triple a b c →
        ∃ h, h∈triple a b c ∧ pair d h∈sourcePairs) := by
  decide

/-- After three zero replies containing a complete faulty pair, an
    adversarial fourth reply makes two distinct slopes compatible. -/
theorem paired_zero_collision (s : Q → F) (allowed : Finset Q → Prop)
    (T E : Finset Q) (g d : Q) (hT : T=insert g E) (hd : d∉T)
    (hE : allowed E) (hD : allowed {d}) :
    Collision s allowed (insert d T) (put zeros d (line (s d) (-s g,1))) := by
  let z : F × F := (-s g,1)
  have hn : g≠d := by
    intro he
    apply hd
    rw [hT,← he]
    simp
  refine ⟨(0,0),z,{d},E,hD,hE,zero_ne_one,?_,?_⟩
  · intro i hi hb
    have hne : i≠d := by simpa using hb
    simp [put,zeros,hne,line]
  · intro i hi hb
    by_cases he : i=d
    · subst i
      simp [put,z]
    · have hmem : i∈T := by simpa [he] using hi
      have hig : i=g := by simpa [hT,hb] using hmem
      subst i
      simp [put,zeros,hn,line,z]

/-- Two states compatible with three reports can be extended to a common
    fourth report if the first state may also lose the fourth reading,
    while the other state gives its genuine fourth value. -/
theorem extend_two_worlds (s : Q → F) (allowed : Finset Q → Prop)
    (T : Finset Q) (y : Q → F) (v w : F × F) (h j d : Q)
    (hv : Matches s T {h} v y) (hw : Matches s T {j} w y)
    (hne : v.2≠w.2) (hpair : allowed (pair d h)) (hsingle : allowed {j}) :
    Collision s allowed (insert d T) (put y d (line (s d) w)) := by
  refine ⟨v,w,pair d h,{j},hpair,hsingle,hne,?_,?_⟩
  · intro i hi hb
    have hd : i≠d := fun he => hb (by simp [pair,he])
    have hh : i≠h := fun he => hb (by simp [pair,he])
    have ht : i∈T := by simpa [hd] using hi
    simp only [put,if_neg hd]
    exact hv i ht (by simpa using hh)
  · intro i hi hb
    by_cases he : i=d
    · subst i
      simp [put]
    · have ht : i∈T := by simpa [he] using hi
      simp only [put,if_neg he]
      exact hw i ht hb

/-- If the initial triple meets all three sources, the normalized third
    answer 1 admits three interpolants. The mate of any fourth probe can
    be faulty together with it; another interpolant supplies the reply. -/
theorem split_triple_collision (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hsingle : ∀ i : Q, allowed {i})
    (a b c d h : Q) (hab : a≠b) (hc : c∉pair a b)
    (hh : h∈triple a b c) (hpair : allowed (pair d h)) :
    ∃ r : F, Collision s allowed (insert d (triple a b c)) (put (put zeros c 1) d r) := by
  have hca : c≠a := fun he => hc (by simp [pair,he])
  have hcb : c≠b := fun he => hc (by simp [pair,he])
  let A := interp (s b) (s c) 0 1
  let B := interp (s a) (s c) 0 1
  let Z : F × F := (0,0)
  let y : Q → F := put zeros c 1
  let T := triple a b c
  have hA0 : A.2≠0 := by
    change (1-0)/(s c-s b) ≠ 0
    exact div_ne_zero (by simp) (sub_ne_zero.mpr (fun he => hcb (hs he)))
  have hB0 : B.2≠0 := by
    change (1-0)/(s c-s a) ≠ 0
    exact div_ne_zero (by simp) (sub_ne_zero.mpr (fun he => hca (hs he)))
  have hz : Matches s T {c} Z y := by
    intro i hi hn
    have hne : i≠c := by simpa using hn
    simp [Z,y,put,zeros,hne,line]
  have ha : Matches s T {a} A y := by
    intro i hi hn
    have hne : i≠a := by simpa using hn
    have hm : i=c ∨ i=b := by simpa [T,triple,pair,hne] using hi
    rcases hm with he | he
    · subst i
      simp [A,y,put,interp_right _ _ _ _ (fun he => hcb (hs he.symm))]
    · subst i
      simp [A,y,put,zeros,hcb.symm,interp_left]
  have hb : Matches s T {b} B y := by
    intro i hi hn
    have hne : i≠b := by simpa using hn
    have hm : i=c ∨ i=a := by simpa [T,triple,pair,hne] using hi
    rcases hm with he | he
    · subst i
      simp [B,y,put,interp_right _ _ _ _ (fun he => hca (hs he.symm))]
    · subst i
      simp [B,y,put,zeros,hca.symm,interp_left]
  have hm : h=c ∨ h=a ∨ h=b := by simpa [triple,pair] using hh
  rcases hm with he | he | he
  · subst h
    exact ⟨line (s d) A,extend_two_worlds s allowed T y Z A c a d hz ha
      (Ne.symm hA0) hpair (hsingle a)⟩
  · subst h
    exact ⟨line (s d) Z,extend_two_worlds s allowed T y A Z a c d ha hz
      hA0 hpair (hsingle c)⟩
  · subst h
    exact ⟨line (s d) Z,extend_two_worlds s allowed T y B Z b c d hb hz
      hB0 hpair (hsingle c)⟩

/-- Four readings cannot suffice, even adaptively, when each of the
    three disjoint source pairs is allowed to be faulty. -/
theorem four_impossible (s : Fin 6 → F) (hs : Function.Injective s)
    (allowed : Finset (Fin 6) → Prop)
    (hsource : ∀ E, E∈sourcePairs → allowed E)
    (hsingle : ∀ i : Fin 6, allowed {i}) :
    ¬ IAMFormal.Wins (readingGame s allowed) 4 (∅,zeros) := by
  intro hw
  have hx := (wins_iff_exact s allowed 4 ∅ zeros (by simp)).1 hw
  obtain ⟨a,b,hab,h2⟩ := (first_pair_reduction s hs allowed 2).1 hx
  obtain ⟨c,hc,h⟩ := (exact_succ_values s allowed 1 (pair a b) zeros).1 h2
  rcases triple_split a b c hab hc with hp | hn
  · obtain ⟨i,j,g,he,ht,_⟩ := hp
    have hzero : put (zeros : Fin 6 → F) c 0 = zeros := by
      funext k
      simp [put,zeros]
    have h1 := h 0
    rw [hzero] at h1
    obtain ⟨d,hd,hnext⟩ := (exact_succ_values s allowed 0 (triple a b c) zeros).1 h1
    exact hnext (line (s d) (-s g,1))
      (paired_zero_collision s allowed (triple a b c) (pair i j) g d ht hd (hsource _ he) (hsingle d))
  · obtain ⟨d,hd,hnext⟩ :=
      (exact_succ_values s allowed 0 (triple a b c) (put zeros c 1)).1 (h 1)
    obtain ⟨h0,hh,he⟩ := hn d hd
    obtain ⟨r,hr⟩ := split_triple_collision s hs allowed hsingle a b c d h0 hab hc hh (hsource _ he)
    exact hnext r hr

section Full
variable [Fintype Q]

theorem full_exact (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hallowed : ∀ E, allowed E → E.card≤2)
    (h6 : Fintype.card Q=6) (k : Nat) :
    ∀ I y, I.card+k=6 → Exact s allowed k I y := by
  induction k with
  | zero =>
    intro I y hI
    intro hc
    rcases hc with ⟨x,z,E,C,hE,hC,hne,hx,hz⟩
    exact hne (six_identifies s hs I E C x z y (by omega) (hallowed E hE) (hallowed C hC) hx hz)
  | succ k ih =>
    intro I y hI
    obtain ⟨q,hq⟩ := unused_exists I (by omega)
    refine ⟨q,hq,?_⟩
    intro z _
    apply ih
    rw [Finset.card_insert_of_not_mem hq]
    omega
end Full

def ProjectiveExists (s : Fin 6 → F) (allowed : Finset (Fin 6) → Prop) : Prop :=
  ∃ a b c, a≠b ∧ c∉pair a b ∧ GoodTriple s allowed a b c

def IsMinimum (s : Fin 6 → F) (allowed : Finset (Fin 6) → Prop) (k : Nat) : Prop :=
  IAMFormal.Wins (readingGame s allowed) k (∅,zeros) ∧
  ∀ j, j<k → ¬ IAMFormal.Wins (readingGame s allowed) j (∅,zeros)

/-- Complete optimum theorem, for the six-probe model with its mandatory
    source pairs. The exact minimum is five iff the projective criterion
    succeeds, and six iff it fails. No algorithm implementation is assumed. -/
theorem minimum_five_or_six (s : Fin 6 → F) (hs : Function.Injective s)
    (allowed : Finset (Fin 6) → Prop) (hallowed : ∀ E, allowed E → E.card≤2)
    (hsource : ∀ E, E∈sourcePairs → allowed E)
    (hsingle : ∀ i : Fin 6, allowed {i}) :
    (IsMinimum s allowed 5 ↔ ProjectiveExists s allowed) ∧
    (IsMinimum s allowed 6 ↔ ¬ ProjectiveExists s allowed) := by
  classical
  have h5 := five_iff_projective s hs allowed hallowed (by simp : Fintype.card (Fin 6)=6)
  have h4 := four_impossible s hs allowed hsource hsingle
  have hw6 : IAMFormal.Wins (readingGame s allowed) 6 (∅,zeros) :=
    exact_to_wins s allowed 6 ∅ zeros (full_exact s hs allowed hallowed (by simp) 6 ∅ zeros (by simp))
  have hl4 := (IAMFormal.loses_iff_not_wins (readingGame s allowed) 4 (∅,zeros)).2 h4
  constructor
  · constructor
    · intro h
      exact h5.1 h.1
    · intro h
      have hwin := h5.2 h
      have hmin := IAMFormal.exact_threshold (readingGame s allowed) 4 (∅,zeros) hwin hl4
      exact ⟨hmin.1,fun j hj => hmin.2 j (by omega)⟩
  · constructor
    · intro h hp
      exact h.2 5 (by omega) (h5.2 hp)
    · intro hn
      have hl5 := (IAMFormal.loses_iff_not_wins (readingGame s allowed) 5 (∅,zeros)).2
        (fun h => hn (h5.1 h))
      have hmin := IAMFormal.exact_threshold (readingGame s allowed) 5 (∅,zeros) hw6 hl5
      exact ⟨hmin.1,fun j hj => hmin.2 j (by omega)⟩

#print axioms triple_split
#print axioms four_impossible
#print axioms full_exact
#print axioms minimum_five_or_six

end IAMFormal.Geometry
