/* Guest-only call into the exact A5650BT SDK manager startup. */
extern void *dlopen(const char *, int);
extern void *dlsym(void *, const char *);
extern long write(int, const void *, unsigned);
#define RTLD_NOW 2
#define RTLD_GLOBAL 0x100
static void line(const char *s){const char *p=s;while(*p)++p;write(2,s,(unsigned)(p-s));}
static void number(int value){char b[20],r[12];int n=0,m=0;if(value<0){b[n++]='-';value=-value;}do{r[m++]=(char)('0'+value%10);value/=10;}while(value&&m<12);while(m)b[n++]=r[--m];b[n++]='\n';write(2,b,n);}
__attribute__((constructor)) static void start(void){
 line("A5650_CLIENT_ENTER\n");
 void *std=dlopen("libstdc++.so.6",RTLD_NOW|RTLD_GLOBAL);
 void *lib=dlopen("libspcarplay.so.5",RTLD_NOW|RTLD_GLOBAL);
 if(!std||!lib){line("A5650_CLIENT_DLOPEN_FAIL\n");return;}
 void (*ctor)(void*,const char*,unsigned,void*)=dlsym(std,"_ZNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEC1EPKcjRKS3_");
 void *(*create)(void*)=dlsym(lib,"_ZN9spcarplay16SPCarPlayManager6createERKNSt7__cxx1112basic_stringIcSt11char_traitsIcESaIcEEE");
 int (*startup)(void*)=dlsym(lib,"_ZN9spcarplay20SPCarPlayManagerImpl7startupEv");
 if(!ctor){line("A5650_CLIENT_CTOR_MISSING\n");return;}
 if(!create){line("A5650_CLIENT_CREATE_MISSING\n");return;}
 if(!startup){line("A5650_CLIENT_STARTUP_MISSING\n");return;}
 unsigned char str[32]={0};char allocator=0;
 ctor(str,"5.5.4",5,&allocator);
 line("A5650_CLIENT_FACTORY_CALL\n");
 void *manager=create(str);
 if(!manager){line("A5650_CLIENT_FACTORY_NULL\n");return;}
 line("A5650_CLIENT_STARTUP_CALL\n");
 int rc=startup(manager);
 line("A5650_CLIENT_STARTUP_RC=");number(rc);
}
