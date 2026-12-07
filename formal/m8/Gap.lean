import Mathlib.Algebra.Field.ZMod
import Mathlib.FieldTheory.Finite.Basic
import Mathlib.Data.Nat.Prime.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.NormNum

/-! M8 soundness: typed modular arithmetic, composite witnesses, and
    complete next-prime intervals. The JSON parser and Python program
    are not imported, trusted, or claimed to be formally verified. -/
set_option autoImplicit false
namespace IAMM8

/-- Binary modular exponentiation; recursive calls halve the exponent. -/
def powMod (a k n : Nat) : Nat :=
  if h : k = 0 then 1 % n
  else
    let x := powMod a (k / 2) n
    let y := (x * x) % n
    if k % 2 = 0 then y else (y * a) % n
termination_by k
decreasing_by omega

theorem powMod_correct (a k n : Nat) : powMod a k n = a^k % n := by
  induction k using Nat.strong_induction_on with
  | h k ih =>
    rw [powMod]
    by_cases hz : k = 0
    · simp [hz]
    · simp only [dif_neg hz]
      have hlt : k / 2 < k := by omega
      rw [ih _ hlt]
      have hsq : (a ^ (k/2) % n * (a ^ (k/2) % n)) % n =
          a ^ (k/2+k/2) % n := by
        rw [← Nat.mul_mod, ← pow_add]
      rw [hsq]
      split
      · rename_i he
        have hk : k/2+k/2=k := by omega
        rw [hk]
      · rename_i ho
        have hk : k/2+k/2+1=k := by omega
        calc
          (a ^ (k/2+k/2) % n * a) % n =
              (a ^ (k/2+k/2) % n * (a%n))%n := by
                simpa only [Nat.mod_mod] using (Nat.mul_mod (a ^ (k/2+k/2) % n) a n)
          _ = (a ^ (k/2+k/2) * a)%n := (Nat.mul_mod _ _ _).symm
          _ = a^k%n := by rw [← pow_succ, hk]

theorem powMod_cast (a k n : Nat) :
    (powMod a k n : ZMod n) = (a : ZMod n)^k := by
  rw [powMod_correct, ZMod.natCast_mod, Nat.cast_pow]

/-- Every square root of one in a field is one or minus one. -/
theorem square_one {K : Type*} [Field K] (x : K) (h : x^2 = 1) :
    x = 1 ∨ x = -1 := by
  have he : (x-1)*(x+1) = 0 := by
    calc
      (x-1)*(x+1) = x^2-1 := by ring
      _ = 0 := by rw [h]; simp
  rcases mul_eq_zero.mp he with h1 | h2
  · exact Or.inl (sub_eq_zero.mp h1)
  · right
    calc x = (x+1)-1 := by ring
         _ = -1 := by rw [h2]; ring

/-- The strong-test condition for a power of order dividing a power of two. -/
theorem two_power_one {K : Type*} [Field K] (x : K) (s : Nat)
    (h : x^(2^s : Nat)=1) :
    x=1 ∨ ∃ j<s, x^(2^j : Nat) = -1 := by
  induction s with
  | zero =>
    left
    simpa using h
  | succ s ih =>
    have hh : (x^(2^s : Nat))^2 = 1 := by
      rw [← pow_mul, ← pow_succ]
      exact h
    rcases square_one _ hh with hy | hy
    · rcases ih hy with hz | ⟨j,hj,hz⟩
      · exact Or.inl hz
      · exact Or.inr ⟨j,by omega,hz⟩
    · exact Or.inr ⟨s,by omega,hy⟩

/-- Miller--Rabin rejection is a mathematical proof of nonprimality,
    not a probabilistic claim. Only rejection, not acceptance, is used. -/
theorem strong_rejection (n a d s : Nat)
    (hn : 5 ≤ n) (ha : 2 ≤ a) (ha' : a ≤ n-2)
    (hdecomp : n-1=d*2^s)
    (hfirst : powMod a d n ≠ 1)
    (hrest : ∀ j<s, powMod a (d*2^j) n ≠ n-1) : ¬ n.Prime := by
  intro hp
  letI : Fact n.Prime := ⟨hp⟩
  have hanz : (a : ZMod n) ≠ 0 := by
    intro hz
    have hd := (ZMod.natCast_zmod_eq_zero_iff_dvd a n).1 hz
    have hle := Nat.le_of_dvd (by omega : 0 < a) hd
    omega
  have hf := ZMod.pow_card_sub_one_eq_one hanz
  rw [hdecomp, pow_mul] at hf
  rcases two_power_one ((a : ZMod n)^d) s hf with h | ⟨j,hj,h⟩
  · have hh : (powMod a d n : ZMod n)=1 := (powMod_cast a d n).trans h
    have hv := congrArg ZMod.val hh
    rw [ZMod.val_natCast, ZMod.val_one''] at hv
    · have hlt : powMod a d n < n := by
        rw [powMod_correct]
        exact Nat.mod_lt _ (by omega)
      rw [Nat.mod_eq_of_lt hlt] at hv
      exact hfirst hv
    · omega
  · rw [← pow_mul] at h
    have hn1 : ((n-1 : Nat) : ZMod n) = -1 := by
      rw [Nat.cast_sub (by omega : 1 ≤ n), ZMod.natCast_self, Nat.cast_one, zero_sub]
    have hh : (powMod a (d*2^j) n : ZMod n) = ((n-1 : Nat) : ZMod n) :=
      (powMod_cast a _ n).trans (h.trans hn1.symm)
    have hv := (ZMod.natCast_eq_natCast_iff' _ _ _).1 hh
    have hlt : powMod a (d*2^j) n < n := by
      rw [powMod_correct]
      exact Nat.mod_lt _ (by omega)
    rw [Nat.mod_eq_of_lt hlt, Nat.mod_eq_of_lt (by omega : n-1<n)] at hv
    exact hrest j hj hv

inductive CompositeWitness where
  | neither
  | divisor (d : Nat)
  | mr (a d s : Nat)
  deriving Repr, DecidableEq

def compositeOK (n : Nat) : CompositeWitness → Bool
  | .neither => decide (n<2)
  | .divisor d => decide (2≤d ∧ d<n ∧ n%d=0)
  | .mr a d s =>
    decide (5≤n ∧ 2≤a ∧ a≤n-2 ∧ 0<s ∧ d%2=1 ∧ n-1=d*2^s) &&
    (decide (powMod a d n ≠ 1) &&
      (List.range s).all (fun j => decide (powMod a (d*2^j) n ≠ n-1)))

theorem compositeOK_sound (n : Nat) (w : CompositeWitness)
    (h : compositeOK n w = true) : ¬ n.Prime := by
  cases w with
  | neither =>
    have hn : n<2 := of_decide_eq_true h
    exact fun hp => (not_le_of_gt hn) hp.two_le
  | divisor d =>
    have hd : 2≤d ∧ d<n ∧ n%d=0 := of_decide_eq_true h
    exact Nat.not_prime_of_dvd_of_lt (Nat.dvd_of_mod_eq_zero hd.2.2) hd.1 hd.2.1
  | mr a d s =>
    simp only [compositeOK, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at h
    rcases h with ⟨⟨hn,ha,ha',_,_,hd⟩,hfirst,hrest⟩
    exact strong_rejection n a d s hn ha ha' hd hfirst
      (fun j hj => hrest j (List.mem_range.mpr hj))

def gapOK (i : Nat) : List CompositeWitness → Bool
  | [] => true
  | w::ws => compositeOK i w && gapOK (i+1) ws

/-- The checker proves nonprimality at every integer, not just at a supplied
    subset. The list positions, rather than untrusted labels, bind witnesses. -/
theorem gapOK_sound (ws : List CompositeWitness) :
    ∀ (i : Nat), gapOK i ws = true → ∀ (j : Nat), i ≤ j → j < i + ws.length → ¬ j.Prime := by
  induction ws with
  | nil =>
    intro i _ j hi hj
    simp at hj
    omega
  | cons w ws ih =>
    intro i h j hi hj
    simp only [gapOK, Bool.and_eq_true] at h
    by_cases he : j=i
    · subst j
      exact compositeOK_sound i w h.1
    · apply ih (i+1) h.2 j
      · omega
      · simp only [List.length_cons] at hj
        omega

def IsNextPrime (start n : Nat) : Prop :=
  start < n ∧ n.Prime ∧ ∀ j, start < j → j < n → ¬ j.Prime

def nextOK (primeOK : Nat → Bool) (start cap n : Nat)
    (ws : List CompositeWitness) : Bool :=
  decide (start<n ∧ n-start≤cap ∧ ws.length=n-start-1) &&
    (primeOK n && gapOK (start+1) ws)

/-- The only interface required of a prime-certificate backend is its own
    soundness implication. ECPP is NOT assumed sound by this theorem. -/
theorem nextOK_sound (primeOK : Nat → Bool)
    (hprime : ∀ n, primeOK n=true → n.Prime)
    (start cap n : Nat) (ws : List CompositeWitness)
    (h : nextOK primeOK start cap n ws=true) :
    IsNextPrime start n ∧ n-start≤cap := by
  simp only [nextOK, Bool.and_eq_true, decide_eq_true_eq] at h
  rcases h with ⟨⟨hlt,hcap,hlen⟩,hp,hgap⟩
  refine ⟨⟨hlt,hprime n hp,?_⟩,hcap⟩
  intro j hj hj'
  apply gapOK_sound ws (start+1) hgap j
  · omega
  · omega

#print axioms powMod_correct
#print axioms strong_rejection
#print axioms compositeOK_sound
#print axioms gapOK_sound
#print axioms nextOK_sound

end IAMM8
