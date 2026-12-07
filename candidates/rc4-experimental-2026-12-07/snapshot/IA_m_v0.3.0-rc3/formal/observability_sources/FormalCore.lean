import Lean

/-! Core-only formalization. No mathlib dependency. The collision-to-ray
    correspondence is a separate mathematical obligation; it is NOT assumed
    to follow from this file. -/
set_option autoImplicit false
namespace IAMFormal

universe u v w l
structure Game (S : Type u) (Q : Type v) (A : Type w) where
  terminal : S → Prop
  available : S → Q → Prop
  possible : S → Q → A → Prop
  advance : S → Q → A → S

variable {S : Type u} {Q : Type v} {A : Type w}

def Wins (g : Game S Q A) : Nat → S → Prop
  | 0, s => g.terminal s
  | k+1, s => g.terminal s ∨
      ∃ q, g.available s q ∧ ∀ a, g.possible s q a →
        Wins g k (g.advance s q a)

def Loses (g : Game S Q A) : Nat → S → Prop
  | 0, s => ¬ g.terminal s
  | k+1, s => (¬ g.terminal s) ∧
      ∀ q, g.available s q → ∃ a, g.possible s q a ∧
        Loses g k (g.advance s q a)

/-- The lower-bound game is exactly the negation of the upper-bound game. -/
theorem loses_iff_not_wins (g : Game S Q A) (k : Nat) :
    ∀ s, Loses g k s ↔ ¬ Wins g k s := by
  classical
  induction k with
  | zero =>
    intro s
    rfl
  | succ k ih =>
    intro s
    simp only [Loses, Wins]
    constructor
    · intro h hw
      rcases hw with ht | ⟨q, hq, hwin⟩
      · exact h.1 ht
      · rcases h.2 q hq with ⟨a, ha, hl⟩
        exact (ih (g.advance s q a)).1 hl (hwin a ha)
    · intro h
      refine ⟨fun ht => h (Or.inl ht), ?_⟩
      intro q hq
      apply Classical.byContradiction
      intro hn
      apply h
      refine Or.inr ⟨q, hq, ?_⟩
      intro a ha
      apply Classical.byContradiction
      intro hnot
      exact hn ⟨a, ha, (ih (g.advance s q a)).2 hnot⟩

/-- Soundness of conflicting upper/lower claims. -/
theorem not_both (g : Game S Q A) (k : Nat) (s : S)
    (hu : Wins g k s) (hl : Loses g k s) : False :=
  (loses_iff_not_wins g k s).1 hl hu

/-- Budget means AT MOST k queries; early stopping is admitted. -/
theorem wins_step (g : Game S Q A) (k : Nat) :
    ∀ s, Wins g k s → Wins g (k+1) s := by
  induction k with
  | zero =>
    intro s h
    exact Or.inl h
  | succ k ih =>
    intro s h
    simp only [Wins] at h ⊢
    rcases h with ht | ⟨q, hq, hwin⟩
    · exact Or.inl ht
    · exact Or.inr ⟨q, hq, fun a ha => ih (g.advance s q a) (hwin a ha)⟩

theorem wins_add (g : Game S Q A) (k : Nat) (s : S) (extra : Nat) :
    Wins g k s → Wins g (k+extra) s := by
  induction extra with
  | zero =>
    intro h
    simpa using h
  | succ j ih =>
    intro h
    simpa only [Nat.add_succ] using wins_step g (k+j) s (ih h)

/-- An upper certificate at k+1 and lower certificate at k establish a minimum. -/
theorem exact_threshold (g : Game S Q A) (k : Nat) (s : S)
    (hu : Wins g (k+1) s) (hl : Loses g k s) :
    Wins g (k+1) s ∧ ∀ j, j ≤ k → ¬ Wins g j s := by
  refine ⟨hu, ?_⟩
  intro j hj hw
  have heq : j + (k-j) = k := by omega
  have hk := wins_add g j s (k-j) hw
  rw [heq] at hk
  exact not_both g k s hk hl

/-! The concrete semantics of live worlds. A world includes an entire state
    and ONE allowed fault cause, rather than a newly selected fault per query. -/
structure History (W : Type u) (Q : Type v) where
  live : W → Prop
  unused : Q → Prop

variable {W : Type u} {L : Type l}

def Terminal (target : W → L) (h : History W Q) : Prop :=
  ∀ x y, h.live x → h.live y → target x = target y

def Restrict (responds : W → Q → A → Prop) (h : History W Q) (q : Q) (a : A) :
    History W Q where
  live := fun x => h.live x ∧ responds x q a
  unused := fun i => h.unused i ∧ i ≠ q

def worldGame (target : W → L) (responds : W → Q → A → Prop) :
    Game (History W Q) Q A where
  terminal := Terminal target
  available := fun h q => h.unused q
  possible := fun h q a => ∃ x, h.live x ∧ responds x q a
  advance := Restrict responds

/-- A new reading cannot create ambiguity among already compatible worlds. -/
theorem terminal_restrict (target : W → L) (responds : W → Q → A → Prop)
    (h : History W Q) (q : Q) (a : A) (ht : Terminal target h) :
    Terminal target (Restrict responds h q a) := by
  intro x y hx hy
  exact ht x y hx.1 hy.1

/-- Terminal means no pair of compatible worlds with different targets. -/
theorem terminal_iff_no_collision (target : W → L) (h : History W Q) :
    Terminal target h ↔ ¬ ∃ x y, h.live x ∧ h.live y ∧ target x ≠ target y := by
  classical
  constructor
  · intro ht hc
    rcases hc with ⟨x, y, hx, hy, hn⟩
    exact hn (ht x y hx hy)
  · intro hn x y hx hy
    apply Classical.byContradiction
    intro hne
    exact hn ⟨x, y, hx, hy, hne⟩

/-! Residual dimension two and its projection onto dimension one.
    `none` in Option (Option F) represents the zero vector.
    `some none` represents the vertical/kernel direction.
    `some (some r)` represents the nonvertical direction of ratio r.
    The only algebraic premise needed here is surjectivity of normalization
    on a nonzero fiber. For a field, norm(t,w)=w/t when t != 0. -/
section Fibers
variable {F : Type u} [DecidableEq F]

def ray (zero : F) (norm : F → F → F) (t w : F) : Option (Option F) :=
  if t = zero then
    if w = zero then none else some none
  else some (some (norm t w))

def Hit (zero : F) (norm : F → F → F) (D : Option F → Prop) (t w : F) : Prop :=
  ∃ r, ray zero norm t w = some r ∧ D r

/-- The zero fiber meets only the zero vector and the kernel direction. -/
theorem zero_fiber (zero : F) (norm : F → F → F) (D : Option F → Prop)
    (hnontrivial : ∃ w, w ≠ zero) :
    (∀ w, ¬ Hit zero norm D zero w) ↔ ¬ D none := by
  constructor
  · intro h hd
    rcases hnontrivial with ⟨w, hw⟩
    exact h w ⟨none, by simp [ray, hw], hd⟩
  · intro h w hh
    rcases hh with ⟨r, hr, hd⟩
    by_cases hw : w = zero
    · simp [ray, hw] at hr
    · have he : (none : Option F) = r := Option.some.inj (by simpa [ray, hw] using hr)
      rw [← he] at hd
      exact h hd

/-- A nonzero fiber meets every nonkernel direction, and never zero. -/
theorem nonzero_fiber (zero : F) (norm : F → F → F) (D : Option F → Prop)
    (t : F) (ht : t ≠ zero) (hsurj : ∀ r, ∃ w, norm t w = r) :
    (∀ w, ¬ Hit zero norm D t w) ↔ ∀ r, ¬ D (some r) := by
  constructor
  · intro h r hd
    rcases hsurj r with ⟨w, hw⟩
    exact h w ⟨some r, by simp [ray, ht, hw], hd⟩
  · intro h w hh
    rcases hh with ⟨r, hr, hd⟩
    have he : some (norm t w) = r := Option.some.inj (by simpa [ray, ht] using hr)
    rw [← he] at hd
    exact h (norm t w) hd

/-- A four-reading history is a trap iff both remaining choices permit a
    collision. The two sets are in the same projective residual coordinates. -/
theorem no_trap_iff (zero : F) (norm : F → F → F)
    (B C : Option F → Prop) (t w : F) :
    (¬ Hit zero norm (fun r => B r ∧ C r) t w) ↔
    (¬ Hit zero norm B t w ∨ ¬ Hit zero norm C t w) := by
  classical
  constructor
  · intro h
    by_cases hb : Hit zero norm B t w
    · right
      intro hc
      rcases hb with ⟨r, hr, hB⟩
      rcases hc with ⟨r', hr', hC⟩
      have he : r = r' := Option.some.inj (hr.symm.trans hr')
      rw [← he] at hC
      exact h ⟨r, hr, hB, hC⟩
    · exact Or.inl hb
  · intro h ht
    rcases ht with ⟨r, hr, hb, hc⟩
    rcases h with h | h
    · exact h ⟨r, hr, hb⟩
    · exact h ⟨r, hr, hc⟩

/-- Exact reduction of the last two stages. The fourth row may depend on the
    third response. The fifth row may depend on the fourth response.
    The surjectivity premise and collision-set identification must hold. -/
theorem two_stage_criterion (zero : F) (norm : F → F → F)
    (valid : Q → Prop) (D : Q → Option F → Prop)
    (hnontrivial : ∃ t, t ≠ zero)
    (hsurj : ∀ t, t ≠ zero → ∀ r, ∃ w, norm t w = r) :
    (∀ t, ∃ q, valid q ∧ ∀ w, ¬ Hit zero norm (D q) t w) ↔
    ((∃ q, valid q ∧ ¬ D q none) ∧
     (∃ q, valid q ∧ ∀ r, ¬ D q (some r))) := by
  constructor
  · intro h
    rcases h zero with ⟨q, hq, hz⟩
    rcases hnontrivial with ⟨t, ht⟩
    rcases h t with ⟨q', hq', ht'⟩
    exact ⟨⟨q, hq, (zero_fiber zero norm (D q) ⟨t, ht⟩).1 hz⟩,
      ⟨q', hq', (nonzero_fiber zero norm (D q') t ht (hsurj t ht)).1 ht'⟩⟩
  · intro h t
    by_cases ht : t = zero
    · rcases h.1 with ⟨q, hq, hz⟩
      subst t
      exact ⟨q, hq, (zero_fiber zero norm (D q) hnontrivial).2 hz⟩
    · rcases h.2 with ⟨q, hq, hn⟩
      exact ⟨q, hq, (nonzero_fiber zero norm (D q) t ht (hsurj t ht)).2 hn⟩

/-- Form in terms of the two collision-direction sets B and C for each valid
    fourth reading, rather than their intersection. -/
theorem two_stage_last_choices (zero : F) (norm : F → F → F)
    (valid : Q → Prop) (B C : Q → Option F → Prop)
    (hnontrivial : ∃ t, t ≠ zero)
    (hsurj : ∀ t, t ≠ zero → ∀ r, ∃ w, norm t w = r) :
    (∀ t, ∃ q, valid q ∧ ∀ w,
      ¬ Hit zero norm (B q) t w ∨ ¬ Hit zero norm (C q) t w) ↔
    ((∃ q, valid q ∧ ¬ (B q none ∧ C q none)) ∧
     (∃ q, valid q ∧ ∀ r, ¬ (B q (some r) ∧ C q (some r)))) := by
  have h := two_stage_criterion zero norm valid (fun q r => B q r ∧ C q r)
    hnontrivial hsurj
  constructor
  · intro hf
    apply h.1
    intro t
    rcases hf t with ⟨q, hq, hw⟩
    exact ⟨q, hq, fun w => (no_trap_iff zero norm (B q) (C q) t w).2 (hw w)⟩
  · intro hc t
    rcases h.2 hc t with ⟨q, hq, hw⟩
    exact ⟨q, hq, fun w => (no_trap_iff zero norm (B q) (C q) t w).1 (hw w)⟩

end Fibers

#print axioms loses_iff_not_wins
#print axioms exact_threshold
#print axioms terminal_restrict
#print axioms terminal_iff_no_collision
#print axioms zero_fiber
#print axioms nonzero_fiber
#print axioms no_trap_iff
#print axioms two_stage_criterion
#print axioms two_stage_last_choices

end IAMFormal
