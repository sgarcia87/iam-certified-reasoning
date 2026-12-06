import GlobalGame

/-! The full five-reading decision, with early stopping allowed.
    The initial two answers are quotiented by translation. The third and
    fourth answers are scalars in the resulting residual coordinates. -/
set_option autoImplicit false
namespace IAMFormal.Geometry

universe u v
variable {F : Type u} [Field F] [DecidableEq F]
variable {Q : Type v} [DecidableEq Q] [Fintype Q]

def put (y : Q → F) (q : Q) (t : F) : Q → F :=
  fun i => if i=q then t else y i

theorem agree_put (I : Finset Q) (y : Q → F) (q : Q) (t : F) (hq : q∉I) :
    Agree I y (put y q t) := by
  intro i hi
  have hn : i≠q := fun h => hq (h ▸ hi)
  simp [put,hn]

theorem put_agree (I : Finset Q) (y z : Q → F) (q : Q) (h : Agree I y z) :
    Agree (insert q I) (put y q (z q)) z := by
  intro i hi
  by_cases he : i=q
  · subst i
    simp [put]
  · have hm : i∈I := by simpa [he] using hi
    simp [put,he,h i hm]

/-- A strategy observes only the chosen scalar, never unobserved values. -/
theorem exact_succ_values (s : Q → F) (allowed : Finset Q → Prop) (k : Nat)
    (I : Finset Q) (y : Q → F) :
    Exact s allowed (k+1) I y ↔
      ∃ q, q∉I ∧ ∀ t, Exact s allowed k (insert q I) (put y q t) := by
  constructor
  · rintro ⟨q,hq,h⟩
    exact ⟨q,hq,fun t => h _ (agree_put I y q t hq)⟩
  · rintro ⟨q,hq,h⟩
    exact ⟨q,hq,fun z hz => (exact_congr s allowed k _ _ _ (put_agree I y z q hz)).1 (h (z q))⟩

def triple (a b c : Q) : Finset Q := insert c (pair a b)

theorem quad_insert (a b c d : Q) :
    insert d (triple a b c) = four a b c d := by
  ext i
  simp [triple,pair,four,or_comm,or_left_comm,or_assoc]

theorem quad_card (a b c d : Q) (hab : a≠b)
    (hc : c∉pair a b) (hd : d∉triple a b c) :
    (four a b c d).card=4 := by
  rw [← quad_insert,Finset.card_insert_of_not_mem hd,triple,Finset.card_insert_of_not_mem hc]
  have ha : a∉({b}:Finset Q) := by simpa using hab
  rw [pair,Finset.card_insert_of_not_mem ha,Finset.card_singleton]

def Trap (s : Q → F) (allowed : Finset Q → Prop) (a b c d : Q) (r : Option F) : Prop :=
  ∀ e, e∉four a b c d →
    BadDirection s allowed (insert e (four a b c d)) a b c d r

/-- Last reading: a trap is exactly a ray on which every remaining query
    has a colliding continuation. -/
theorem last_step_iff (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hallowed : ∀ E, allowed E → E.card≤2)
    (h6 : Fintype.card Q=6) (a b c d : Q) (hab : a≠b)
    (h4 : (four a b c d).card=4) (y : Q → F) :
    Exact s allowed 1 (four a b c d) y ↔
      ¬ IAMFormal.Hit 0 (fun t w : F => w/t) (Trap s allowed a b c d)
          (residual s a b y c) (residual s a b y d) := by
  classical
  let I := four a b c d
  let B := fun e => BadDirection s allowed (insert e I) a b c d
  let ray := reportDirection s a b c d y
  have bridge : ∀ e, e∉I →
      ((∃ z, Agree I y z ∧ Collision s allowed (insert e I) z) ↔
       ∃ r, ray=some r ∧ B e r) := by
    intro e he
    have h5 : (insert e I).card=5 := by rw [Finset.card_insert_of_not_mem he]; exact congrArg (·+1) h4
    have hb := collision_extension_iff_direction s hs allowed hallowed (insert e I) h5
      a b c d (fun h => hab (hs h)) (Finset.subset_insert e I) h4 y
    constructor
    · rintro ⟨z,hz,hc⟩
      exact hb.1 ⟨z,agree_symm hz,hc⟩
    · intro h
      obtain ⟨z,hz,hc⟩ := hb.2 h
      exact ⟨z,agree_symm hz,hc⟩
  change (∃ e, e∉I ∧ ∀ z, Agree I y z → ¬Collision s allowed (insert e I) z) ↔
    ¬ ∃ r, ray=some r ∧ ∀ e, e∉I → B e r
  constructor
  · rintro ⟨e,he,hgood⟩ ⟨r,hr,htrap⟩
    obtain ⟨z,hz,hc⟩ := (bridge e he).2 ⟨r,hr,htrap e he⟩
    exact hgood z hz hc
  · intro hn
    cases hr : ray with
    | none =>
      obtain ⟨e,he⟩ := unused_exists I (by change (four a b c d).card < Fintype.card Q; omega)
      refine ⟨e,he,?_⟩
      intro z hz hc
      obtain ⟨r,hrr,_⟩ := (bridge e he).1 ⟨z,hz,hc⟩
      rw [hr] at hrr
      contradiction
    | some r =>
      have he : ¬ ∀ e, e∉I → B e r := fun h => hn ⟨r,hr,h⟩
      have hx : ∃ e, e∉I ∧ ¬ B e r := by
        by_contra hn
        apply he
        intro e he
        by_contra hb
        exact hn ⟨e,he,hb⟩
      obtain ⟨e,he,hb⟩ := hx
      refine ⟨e,he,?_⟩
      intro z hz hc
      obtain ⟨r',hr',hb'⟩ := (bridge e he).1 ⟨z,hz,hc⟩
      have hh : r=r' := Option.some.inj (hr.symm.trans hr')
      exact hb (hh.symm ▸ hb')

/-- Residual coordinates after two zero answers and the two later scalars. -/
theorem residual_put_two (s : Q → F) (a b c d : Q) (hab : a≠b)
    (hc : c∉pair a b) (hd : d∉triple a b c) (t w : F) :
    let y := put (put zeros c t) d w
    residual s a b y c=t ∧ residual s a b y d=w := by
  have hca : c≠a := fun h => hc (by simp [pair,h])
  have hcb : c≠b := fun h => hc (by simp [pair,h])
  have hda : d≠a := fun h => hd (by simp [triple,pair,h])
  have hdb : d≠b := fun h => hd (by simp [triple,pair,h])
  have hdc : d≠c := fun h => hd (by simp [triple,h])
  simp [residual,put,zeros,interp,line,hca.symm,hcb.symm,hda.symm,hdb.symm,hdc.symm]

def GoodTriple (s : Q → F) (allowed : Finset Q → Prop) (a b c : Q) : Prop :=
  (∃ d, d∉triple a b c ∧ ¬ Trap s allowed a b c d none) ∧
  (∃ d, d∉triple a b c ∧ ∀ r, ¬ Trap s allowed a b c d (some r))

theorem third_step_iff (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hallowed : ∀ E, allowed E → E.card≤2)
    (h6 : Fintype.card Q=6) (a b : Q) (hab : a≠b) :
    Exact s allowed 3 (pair a b) zeros ↔
      ∃ c, c∉pair a b ∧ GoodTriple s allowed a b c := by
  have continuation : ∀ c, c∉pair a b → ∀ t,
      (Exact s allowed 2 (triple a b c) (put zeros c t) ↔
        ∃ d, d∉triple a b c ∧ ∀ w,
          ¬ IAMFormal.Hit 0 (fun x y : F => y/x) (Trap s allowed a b c d) t w) := by
    intro c hc t
    rw [show (2:Nat)=1+1 by rfl,exact_succ_values]
    constructor
    · rintro ⟨d,hd,h⟩
      refine ⟨d,hd,?_⟩
      intro w
      have hh := h w
      rw [quad_insert] at hh
      have hr := (last_step_iff s hs allowed hallowed h6 a b c d hab
        (quad_card a b c d hab hc hd) _).1 hh
      have he := residual_put_two s a b c d hab hc hd t w
      rw [he.1,he.2] at hr
      exact hr
    · rintro ⟨d,hd,h⟩
      refine ⟨d,hd,?_⟩
      intro w
      rw [quad_insert]
      apply (last_step_iff s hs allowed hallowed h6 a b c d hab
        (quad_card a b c d hab hc hd) _).2
      have he := residual_put_two s a b c d hab hc hd t w
      rw [he.1,he.2]
      exact h w
  rw [show (3:Nat)=2+1 by rfl,exact_succ_values]
  constructor
  · rintro ⟨c,hc,h⟩
    refine ⟨c,hc,?_⟩
    apply (IAMFormal.two_stage_criterion 0 (fun t w : F => w/t)
      (fun d => d∉triple a b c) (Trap s allowed a b c)
      ⟨1,one_ne_zero⟩ (fun t ht => field_normalization_surj t ht)).1
    exact fun t => (continuation c hc t).1 (h t)
  · rintro ⟨c,hc,h⟩
    refine ⟨c,hc,?_⟩
    intro t
    apply (continuation c hc t).2
    exact (IAMFormal.two_stage_criterion 0 (fun t w : F => w/t)
      (fun d => d∉triple a b c) (Trap s allowed a b c)
      ⟨1,one_ne_zero⟩ (fun t ht => field_normalization_surj t ht)).2 h t

/-- Global five-query theorem. No oracle for the first two answers or for
    the collision-to-direction correspondence is assumed. -/
theorem five_iff_projective (s : Q → F) (hs : Function.Injective s)
    (allowed : Finset Q → Prop) (hallowed : ∀ E, allowed E → E.card≤2)
    (h6 : Fintype.card Q=6) :
    IAMFormal.Wins (readingGame s allowed) 5 (∅,zeros) ↔
      ∃ a b c, a≠b ∧ c∉pair a b ∧ GoodTriple s allowed a b c := by
  rw [wins_iff_exact s allowed 5 ∅ zeros (by simp [h6])]
  rw [show (5:Nat)=3+2 by rfl,first_pair_reduction s hs allowed 3]
  constructor
  · rintro ⟨a,b,hab,h⟩
    obtain ⟨c,hc,hg⟩ := (third_step_iff s hs allowed hallowed h6 a b hab).1 h
    exact ⟨a,b,c,hab,hc,hg⟩
  · rintro ⟨a,b,c,hab,hc,hg⟩
    exact ⟨a,b,hab,(third_step_iff s hs allowed hallowed h6 a b hab).2 ⟨c,hc,hg⟩⟩

#print axioms exact_succ_values
#print axioms last_step_iff
#print axioms third_step_iff
#print axioms five_iff_projective

end IAMFormal.Geometry
