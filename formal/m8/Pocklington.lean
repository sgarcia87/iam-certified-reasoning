import Gap
import Mathlib.Data.Nat.Factorization.Basic
import Mathlib.Tactic.Linarith

/-! Pocklington with a partially factored n-1, as used in M8.
    Unlike the Lucas/Pratt criterion, distinct witnesses may be used for
    distinct prime factors, and the known factor need not equal n-1. -/
set_option autoImplicit false
namespace IAMM8

theorem powMod_cast_dvd (a k n r : Nat) (hr : r ∣ n) :
    (powMod a k n : ZMod r) = (a : ZMod r)^k := by
  have h := congrArg (ZMod.castHom hr (ZMod r)) (powMod_cast a k n)
  simpa only [map_natCast, map_pow] using h

/-- If o divides m but not m/q, the full q-adic exponent of m occurs in o. -/
theorem order_factorization_bound (m q o : Nat)
    (hm : m ≠ 0) (ho : o ≠ 0) (hq : q.Prime)
    (hqm : q ∣ m) (hom : o ∣ m) (hnot : ¬ o ∣ m/q) :
    m.factorization q ≤ o.factorization q := by
  classical
  by_contra hn
  have hlt : o.factorization q < m.factorization q := lt_of_not_ge hn
  have hmq : m/q ≠ 0 :=
    Nat.ne_of_gt (Nat.div_pos (Nat.le_of_dvd (Nat.pos_of_ne_zero hm) hqm) hq.pos)
  apply hnot
  apply (Nat.factorization_prime_le_iff_dvd ho hmq).1
  intro p hp
  have hle := (Nat.factorization_prime_le_iff_dvd ho hm).2 hom p hp
  rw [Nat.factorization_div hqm]
  change o.factorization p ≤ m.factorization p - q.factorization p
  by_cases he : p=q
  · subst p
    rw [hq.factorization_self]
    omega
  · have hz : q.factorization p=0 := by
      rw [hq.factorization]
      simp [Finsupp.single_apply,he,Ne.symm he]
    omega

/-- A partial factor of n-1 larger than sqrt(n), with certified prime
    factors and Pocklington witnesses, suffices to prove n prime.
    No unproved primality testing oracle is used. -/
theorem pocklington_sound (n F : Nat)
    (hn : 2 ≤ n) (hF : F ∣ n-1) (hlarge : n < F^2)
    (hrows : ∀ q : Nat, q.Prime → q ∣ F → ∃ a : Nat,
      powMod a (n-1) n=1 ∧ Nat.gcd (powMod a ((n-1)/q) n-1) n=1) :
    n.Prime := by
  classical
  by_contra hnp
  let r := n.minFac
  have hrp : r.Prime := Nat.minFac_prime (by omega)
  have hrn : r ∣ n := Nat.minFac_dvd n
  have hrsmall : r^2 ≤ n := Nat.minFac_sq_le_self (by omega) hnp
  letI : Fact r.Prime := ⟨hrp⟩
  have hr2 := hrp.two_le
  have hm : n-1 ≠ 0 := by omega
  have hF0 : F ≠ 0 := by
    intro he
    simp [he] at hlarge
  have hr0 : r-1 ≠ 0 := by omega
  have hdiv : F ∣ r-1 := by
    apply (Nat.factorization_prime_le_iff_dvd hF0 hr0).1
    intro q hq
    by_cases hqd : q ∣ F
    · have hqm := dvd_trans hqd hF
      obtain ⟨a,ha,hgcd⟩ := hrows q hq hqd
      have hpow : (a : ZMod r)^(n-1)=1 := by
        rw [← powMod_cast_dvd a (n-1) n r hrn,ha,Nat.cast_one]
      have hanz : (a : ZMod r)≠0 := by
        intro he
        rw [he,zero_pow hm] at hpow
        exact zero_ne_one hpow
      let b := powMod a ((n-1)/q) n
      have hbpos : 1 ≤ b := by
        change Nat.gcd (b-1) n=1 at hgcd
        by_contra hh
        have hb0 : b=0 := by omega
        simp [hb0] at hgcd
        omega
      have hbad : (a : ZMod r)^((n-1)/q) ≠ 1 := by
        intro he
        have hb : (b : ZMod r)=1 := (powMod_cast_dvd a ((n-1)/q) n r hrn).trans he
        have hz : ((b-1 : Nat) : ZMod r)=0 := by
          rw [Nat.cast_sub hbpos,hb,Nat.cast_one,sub_self]
        have hd := (ZMod.natCast_zmod_eq_zero_iff_dvd (b-1) r).1 hz
        have hh := Nat.dvd_gcd hd hrn
        change Nat.gcd (b-1) n=1 at hgcd
        rw [hgcd] at hh
        have hle := Nat.le_of_dvd (by decide : 0<1) hh
        omega
      let o := orderOf (a : ZMod r)
      have hom : o ∣ n-1 := orderOf_dvd_of_pow_eq_one hpow
      have ho : o≠0 := by
        intro he
        rw [he,zero_dvd_iff] at hom
        exact hm hom
      have hon : ¬ o ∣ (n-1)/q :=
        fun he => hbad (orderOf_dvd_iff_pow_eq_one.mp he)
      have hor : o ∣ r-1 :=
        orderOf_dvd_of_pow_eq_one (ZMod.pow_card_sub_one_eq_one hanz)
      exact le_trans ((Nat.factorization_prime_le_iff_dvd hF0 hm).2 hF q hq)
        (le_trans (order_factorization_bound (n-1) q o hm ho hq hqm hom hon)
          ((Nat.factorization_prime_le_iff_dvd ho hr0).2 hor q hq))
    · have hz : F.factorization q=0 :=
        (Nat.factorization_eq_zero_iff F q).2 (Or.inr (Or.inl hqd))
      rw [hz]
      exact Nat.zero_le _
  have hle : F ≤ r-1 := Nat.le_of_dvd (by omega) hdiv
  have hsq : F^2 ≤ r^2 := by
    have hfr : F≤r := by omega
    simpa [pow_two] using Nat.mul_le_mul hfr hfr
  omega

/-- A typed proof tree. The base case is the prime 2. A factor entry
    stores (positive exponent, base, child prime certificate). -/
inductive PrimeCert where
  | two
  | node (n : Nat) (factors : List (Nat × Nat × PrimeCert))

def PrimeCert.number : PrimeCert → Nat
  | .two => 2
  | .node n _ => n

def knownProduct : List (Nat × Nat × PrimeCert) → Nat
  | [] => 1
  | row::rows => row.2.2.number ^ row.1 * knownProduct rows

theorem prime_dvd_knownProduct (q : Nat) (hq : q.Prime)
    (fs : List (Nat × Nat × PrimeCert)) (hd : q ∣ knownProduct fs) :
    ∃ row ∈ fs, q ∣ row.2.2.number := by
  induction fs with
  | nil =>
    have hle : q≤1 := Nat.le_of_dvd (by decide) hd
    have := hq.two_le
    omega
  | cons row fs ih =>
    simp only [knownProduct] at hd
    rcases hq.dvd_mul.mp hd with h1 | h2
    · exact ⟨row,List.mem_cons_self _ _,hq.dvd_of_dvd_pow h1⟩
    · obtain ⟨r,hr,hq'⟩ := ih h2
      exact ⟨r,List.mem_cons_of_mem _ hr,hq'⟩

def rowOK (n e a q : Nat) : Bool :=
  decide (0<e ∧ 1<a ∧ a<n ∧ q<n) &&
    decide (powMod a (n-1) n=1 ∧ Nat.gcd (powMod a ((n-1)/q) n-1) n=1)

/-- Fuel limits proof-tree depth. No search or primality oracle is invoked.
    The actual accepted factor product is checked, so redundant entries
    are harmless. Sortedness and Python's engineering limits are not
    part of the mathematical acceptance relation here. -/
def primeCheck : Nat → PrimeCert → Bool
  | 0, _ => false
  | _+1, .two => true
  | fuel+1, .node n fs =>
    let F := knownProduct fs
    decide (2≤n ∧ F ∣ n-1 ∧ n<F^2) &&
      fs.all (fun r => rowOK n r.1 r.2.1 r.2.2.number && primeCheck fuel r.2.2)

theorem primeCheck_sound (fuel : Nat) (c : PrimeCert)
    (h : primeCheck fuel c=true) : c.number.Prime := by
  induction fuel generalizing c with
  | zero => simp [primeCheck] at h
  | succ fuel ih =>
    cases c with
    | two => exact Nat.prime_two
    | node n fs =>
      simp only [primeCheck, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true] at h
      change n.Prime
      apply pocklington_sound n (knownProduct fs) h.1.1 h.1.2.1 h.1.2.2
      intro q hq hd
      obtain ⟨r,hr,hqr⟩ := prime_dvd_knownProduct q hq fs hd
      have hrow := h.2 r hr
      have hc := ih r.2.2 hrow.2
      have he : q=r.2.2.number := (hc.eq_one_or_self_of_dvd _ hqr).resolve_left hq.ne_one
      have har := hrow.1
      simp only [rowOK,Bool.and_eq_true,decide_eq_true_eq] at har
      exact ⟨r.2.1,by simpa only [he] using har.2⟩

def nextPockOK (fuel start cap n : Nat) (c : PrimeCert)
    (ws : List CompositeWitness) : Bool :=
  nextOK (fun m => decide (m=c.number) && primeCheck fuel c) start cap n ws

theorem nextPockOK_sound (fuel start cap n : Nat) (c : PrimeCert)
    (ws : List CompositeWitness) (h : nextPockOK fuel start cap n c ws=true) :
    IsNextPrime start n ∧ n-start≤cap := by
  apply nextOK_sound _ _ start cap n ws h
  intro m hm
  simp only [Bool.and_eq_true,decide_eq_true_eq] at hm
  rw [hm.1]
  exact primeCheck_sound fuel c hm.2

/-- No typed certificate can skip the genuine prime 7. The conclusion
    covers arbitrary malicious proof trees and gap witnesses. -/
theorem no_skip_seven (fuel cap : Nat) (c : PrimeCert) (ws : List CompositeWitness) :
    nextPockOK fuel 6 cap 11 c ws ≠ true := by
  intro h
  have h' := (nextPockOK_sound fuel 6 cap 11 c ws h).1
  exact h'.2.2 7 (by decide) (by decide) (by decide)

#print axioms order_factorization_bound
#print axioms pocklington_sound
#print axioms prime_dvd_knownProduct
#print axioms primeCheck_sound
#print axioms nextPockOK_sound
#print axioms no_skip_seven

end IAMM8
