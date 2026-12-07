// Candidate generator only. Primality is established by the separate checker.
#include <gmpxx.h>
#include <vector>
#include <iostream>
#include <chrono>
using Z=mpz_class;
int main(int argc,char** argv){
 if(argc!=2)return 2;
 unsigned start=std::stoul(argv[1]);
 Z q;if(!(std::cin>>q)||q<3||!mpz_odd_p(q.get_mpz_t())||mpz_sizeinbase(q.get_mpz_t(),2)>8192)return 2;
 const unsigned M=30000,L=100000;
 Z n0=q*(q-1-2*Z(start))+1,step=2*q;if(n0-step*(M-1)<=q)return 2;
 std::vector<bool> composite(L+1),blocked(M);
 for(unsigned p=2;p<=L;p++)if(!composite[p]){
  if(p<=L/p)for(unsigned j=p*p;j<=L;j+=p)composite[j]=true;
  if(p==2)continue;
  unsigned a=mpz_fdiv_ui(n0.get_mpz_t(),p), b=mpz_fdiv_ui(step.get_mpz_t(),p);
  Z inv,bb=b,pp=p;
  if(!mpz_invert(inv.get_mpz_t(),bb.get_mpz_t(),pp.get_mpz_t()))continue;
  unsigned r=(static_cast<unsigned long>(a)*inv.get_ui())%p;
  for(unsigned j=r;j<M;j+=p)blocked[j]=true;
 }
 unsigned screened=0;auto t=std::chrono::steady_clock::now();
 for(unsigned j=0;j<M;j++)if(!blocked[j]){
  Z n=n0-step*j;screened++;
  if(screened%50==0)std::cerr<<"screened "<<screened<<" j="<<j<<"\n";
  if(mpz_probab_prime_p(n.get_mpz_t(),15)==0)continue;
  Z nm=n-1,exp=nm/q;
  for(unsigned a=2;a<100;a++){
   Z A=a,x,g;mpz_powm(x.get_mpz_t(),A.get_mpz_t(),nm.get_mpz_t(),n.get_mpz_t());if(x!=1)continue;
   mpz_powm(x.get_mpz_t(),A.get_mpz_t(),exp.get_mpz_t(),n.get_mpz_t());x-=1;mpz_gcd(g.get_mpz_t(),x.get_mpz_t(),n.get_mpz_t());
   if(g!=1)continue;
   std::cout<<"{\"j\":"<<(j+start)<<",\"screened\":"<<screened<<",\"q\":\""<<q<<"\",\"n\":\""<<n<<"\",\"a\":\""<<a<<"\",\"seconds\":"<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count()<<"}\n";return 0;
  }
 }
 std::cerr<<"no candidate in bounded search\n";return 1;
}
