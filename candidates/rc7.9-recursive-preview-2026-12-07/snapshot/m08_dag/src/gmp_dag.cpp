// Exact arithmetic backend for the hybrid certificate. No probable-prime test here.
// A batch of unit-Z obligations is checked before any scalar result is trusted.
#include <gmpxx.h>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Z=mpz_class;
void need(bool x,const char* m){if(!x)throw std::runtime_error(m);}
Z mod(const Z& x,const Z& n){Z r;mpz_mod(r.get_mpz_t(),x.get_mpz_t(),n.get_mpz_t());return r;}
Z gcd(const Z& x,const Z& n){Z r;mpz_gcd(r.get_mpz_t(),x.get_mpz_t(),n.get_mpz_t());return r;}
Z powm(const Z& a,const Z& e,const Z& n){Z r;mpz_powm(r.get_mpz_t(),a.get_mpz_t(),e.get_mpz_t(),n.get_mpz_t());return r;}
struct P{Z x=0,y=0,z=1;bool inf=true;};
struct E{
 Z n,a,b,product=1; unsigned pending=0; unsigned long doubles=0,adds=0,gcds=0;
 Z m(const Z& x)const{return mod(x,n);}
 Z sq(const Z& x)const{return m(x*x);}
 void flush(){if(pending){++gcds;need(gcd(product,n)==1,"nonunit projective coordinate");product=1;pending=0;}}
 P finite(Z x,Z y,Z z){product=m(product*z);if(++pending==32)flush();return {x,y,z,false};}
 bool on(const P& p)const{if(p.inf)return true;Z z2=sq(p.z),z4=sq(z2),z6=m(z4*z2);return m(p.y*p.y-p.x*p.x*p.x-a*p.x*z4-b*z6)==0;}
 P dbl(const P& p){
  if(p.inf||p.y==0)return P{};
  ++doubles;Z A=sq(p.x), B=sq(p.y), C=sq(B),D=m(2*(sq(m(p.x+B))-A-C));
  Z E=m(3*A+a*sq(sq(p.z))),F=sq(E),X=m(F-2*D),Y=m(E*(D-X)-8*C),W=m(2*p.y*p.z);
  return finite(X,Y,W);
 }
 P add(const P& p,const P& q){
  if(p.inf)return q;if(q.inf)return p;
  ++adds;Z zz=sq(p.z),ww=sq(q.z),U=m(p.x*ww),V=m(q.x*zz),S=m(p.y*q.z*ww),T=m(q.y*p.z*zz);
  Z H=m(V-U),R=m(T-S);
  if(H==0){if(R==0)return dbl(p);need(m(S+T)==0,"mixed vertical branch");return P{};}
  Z HH=sq(H),HHH=m(H*HH),I=m(U*HH),X=m(sq(R)-HHH-2*I),Y=m(R*(I-X)-S*HHH),W=m(p.z*q.z*H);
  return finite(X,Y,W);
 }
 P mul(const Z& k,const P& p){
  need(k>=0,"negative scalar");if(k==0||p.inf)return P{};
  std::vector<P> tab(16);tab[1]=p;for(unsigned i=2;i<16;++i)tab[i]=i%2?add(tab[i-1],p):dbl(tab[i/2]);
  P r;for(char c:k.get_str(16)){for(int i=0;i<4;i++)r=dbl(r);unsigned d=c<='9'?c-'0':c-'a'+10;if(d)r=add(r,tab[d]);}
  flush();need(on(r),"point off curve");return r;
 }
};
bool witness(const Z& n,const std::string& tag,const Z& a){if(tag=="divisor")return a>1&&a<n&&mod(n,a)==0;if(tag=="neither")return n>=0&&n<2&&a==n;if(tag!="MR"||n<5||!mpz_odd_p(n.get_mpz_t())||a<2||a>n-2)return false;Z d=n-1;unsigned long s=mpz_scan1(d.get_mpz_t(),0);d>>=s;Z x=powm(a,d,n);if(x==1)return false;for(unsigned long i=0;i<s;i++){if(x==n-1)return false;x=mod(x*x,n);}return true;}
int main(){try{
 std::string mode;unsigned long count;need(bool(std::cin>>mode>>count)&&count<=100000,"header");unsigned long ds=0,as=0,gs=0;
 if(mode=="curve")for(unsigned long i=0;i<count;i++){
  Z n,q,s,a,x,y;need(bool(std::cin>>n>>q>>s>>a>>x>>y),"step");need(n>2&&q>1&&q<n&&s>0&&a>=0&&a<n&&x>=0&&x<n&&y>=0&&y<n&&(q-1)*(q-1)>4*n,"step bounds");
  Z b=mod(y*y-x*x*x-a*x,n);need(gcd(16*(4*a*a*a+27*b*b),n)==1,"singular curve");E e{n,a,b};P p{x,y,1,false};need(e.on(p),"initial point");P r=e.mul(s,p);need(!r.inf,"zero witness");P t=e.mul(q,r);need(t.inf,"order witness");e.flush();ds+=e.doubles;as+=e.adds;gs+=e.gcds;
 }else if(mode=="gap")for(unsigned long i=0;i<count;i++){Z n,a;std::string tag;need(bool(std::cin>>n>>tag>>a),"gap row");need(witness(n,tag,a),"invalid gap witness");}
 else if(mode=="pock")for(unsigned long i=0;i<count;i++){Z n,q,a;need(bool(std::cin>>n>>q>>a),"Pocklington row");need(n>2&&q>1&&q<n&&(n-1)%q==0&&q*q>n&&a>1&&a<n,"Pocklington bounds");need(powm(a,n-1,n)==1&&gcd(powm(a,(n-1)/q,n)-1,n)==1,"Pocklington witness");}
 else if(mode=="pock_factor")for(unsigned long i=0;i<count;i++){Z n,q,a;need(bool(std::cin>>n>>q>>a),"factor row");need(n>2&&q>1&&q<n&&(n-1)%q==0&&a>1&&a<n,"factor bounds");need(powm(a,n-1,n)==1&&gcd(powm(a,(n-1)/q,n)-1,n)==1,"factor witness");}
 else throw std::runtime_error("mode");std::string junk;need(!(std::cin>>junk),"extra input");std::cout<<count<<" checked\n";std::cerr<<"doublings="<<ds<<" additions="<<as<<" batch_gcd="<<gs<<"\n";return 0;
 }catch(const std::bad_alloc& e){std::cerr<<e.what()<<"\n";return 3;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
