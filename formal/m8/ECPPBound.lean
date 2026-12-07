import Pocklington

/-! ECPP: exact order and integer-bound part ONLY.
    A concrete elliptic arithmetic checker must still establish the local
    reduction and Hasse cardinality hypotheses. No ECPP record is certified
    solely by this file. -/
set_option autoImplicit false
namespace IAMM8

theorem prime_order_dvd_card {G : Type*} [Group G] [Fintype G]
    (q : Nat) (hq : q.Prime) (P : G) (hne : P ≠ 1) (hpow : P^q = 1) :
    q ∣ Fintype.card G := by
  letI : Fact q.Prime := ⟨hq⟩
  have he : orderOf P = q := orderOf_eq_prime_iff.mpr ⟨hpow,hne⟩
  rw [← he]
  exact orderOf_dvd_card P

/-- An integer fourth-root upper bound avoids floating-point rounding.
    If n is composite, its smallest prime factor r satisfies r^2 <= n.
    A local group cardinality m with q | m and m <= r+1+2u then contradicts
    q > (u+1)^2 whenever n <= u^4. -/
theorem ecpp_integer_bound (n q u : Nat) (hn : 2 ≤ n)
    (hu : n ≤ u^4) (hq : (u+1)^2 < q)
    (hlocal : ∀ r : Nat, r.Prime → r ∣ n → r^2 ≤ n →
      ∃ m : Nat, 0 < m ∧ q ∣ m ∧ m ≤ r+1+2*u) :
    n.Prime := by
  by_contra hnprime
  let r := n.minFac
  have hrp : r.Prime := Nat.minFac_prime (by omega)
  have hrd : r ∣ n := Nat.minFac_dvd n
  have hrsq : r^2 ≤ n := Nat.minFac_sq_le_self (by omega) hnprime
  obtain ⟨m,hmpos,hdiv,hm⟩ := hlocal r hrp hrd hrsq
  have hle : r ≤ u^2 := by
    by_contra h
    have hlt : u^2 < r := lt_of_not_ge h
    have hm1 : u^2 * u^2 ≤ u^2*r := Nat.mul_le_mul_left _ (Nat.le_of_lt hlt)
    have hm2 : u^2*r < r*r := Nat.mul_lt_mul_of_pos_right hlt hrp.pos
    have he : u^2*u^2=u^4 := by ring
    rw [he] at hm1
    rw [← pow_two] at hm2
    omega
  have hm' : m ≤ (u+1)^2 := by
    calc
      m ≤ r+1+2*u := hm
      _ ≤ u^2+1+2*u := by omega
      _ = (u+1)^2 := by ring
  have hqle := Nat.le_of_dvd hmpos hdiv
  omega

#print axioms prime_order_dvd_card
#print axioms ecpp_integer_bound

end IAMM8
