// Independent small-field affine reference; exercises projective exceptional cases.
#define main gmp_projective_main
#include "../src/gmp_dag.cpp"
#undef main
#include <numeric>
#include <random>
#include <tuple>
struct S{int x=0,y=0;bool inf=true;};
int m(int x,int p){x%=p;return x<0?x+p:x;}
int inv(int x,int p){for(int i=1;i<p;++i)if(m(x*i,p)==1)return i;throw std::runtime_error("small reference nonunit");}
S add_s(S x,S y,int a,int p){if(x.inf)return y;if(y.inf)return x;int den,num;if(x.x==y.x){if(m(x.y+y.y,p)==0)return {};need(x.y==y.y,"small vertical");num=3*x.x*x.x+a;den=2*x.y;}else{num=y.y-x.y;den=y.x-x.x;}int l=m(m(num,p)*inv(m(den,p),p),p),X=m(l*l-x.x-y.x,p);return {X,m(l*(x.x-X)-x.y,p),false};}
S mul_s(unsigned k,S p,int a,int n){S r;while(k){if(k&1)r=add_s(r,p,a,n);k>>=1;if(k)p=add_s(p,p,a,n);}return r;}
bool prime(int x){if(x<2)return false;for(int d=2;d*d<=x;++d)if(x%d==0)return false;return true;}
int main(){try{
 std::mt19937 gen(7319);unsigned tests=0,comp=0,comp_precheck=0,exceptions=0;
 for(int n:{5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89,97}){
  for(int j=0;j<90;++j){int a=gen()%n,x=gen()%n,y=gen()%n,b=m(y*y-x*x*x-a*x,n);if(m(4*a*a*a+27*b*b,n)==0)continue;E e{n,a,b};P p{x,y,1,false};
   for(unsigned k:{0,1,2,3,4,5,7,8,15,16,17,31,63,127,255,1024}){S w=mul_s(k,{x,y,false},a,n);P z=e.mul(Z(k),p);need(w.inf==z.inf,"infinity mismatch");if(!z.inf){Z zinv;need(mpz_invert(zinv.get_mpz_t(),z.z.get_mpz_t(),e.n.get_mpz_t())!=0,"unit");need(e.m(z.x*zinv*zinv)==w.x&&e.m(z.y*zinv*zinv*zinv)==w.y,"affine/projective mismatch");}++tests;}
  }
 }
 // Synthetic fake elliptic order certificates over composite rings. Any accepted one is fatal.
 for(int n=9;n<=199;n+=2)if(!prime(n)){
  for(int j=0;j<100;++j){int a=gen()%n,x=gen()%n,y=gen()%n,b=m(y*y-x*x*x-a*x,n);if(std::gcd(m(4*a*a*a+27*b*b,n),n)!=1){++comp_precheck;continue;}
   for(int q=3;q<n;++q)if(prime(q)&&(q-1)*(q-1)>4*n){unsigned s=1+gen()%20;E e{n,a,b};bool ok=false;try{P r=e.mul(Z(s),P{x,y,1,false});ok=!r.inf&&e.mul(Z(q),r).inf;}catch(const std::runtime_error&){ok=false;}need(!ok,"false prime over composite ring");++comp;}
  }
 }
 {E e{15,1,1};try{e.add(P{0,1,1,false},P{0,4,1,false});throw std::logic_error("mixed branch accepted");}catch(const std::runtime_error&){++exceptions;}}
 {E e{15,1,9};try{e.dbl(P{0,3,1,false});e.flush();throw std::logic_error("nonunit doubling accepted");}catch(const std::runtime_error&){++exceptions;}}
 {E e{15,1,1};try{e.finite(0,0,0);e.flush();throw std::logic_error("zero triple accepted");}catch(const std::runtime_error&){++exceptions;}}
 std::cout<<"{\"scalar_reference_cases\":"<<tests<<",\"composite_order_controls\":"<<comp<<",\"singular_composite_prechecks\":"<<comp_precheck<<",\"exceptional_controls\":"<<exceptions<<"}\n";
 return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
