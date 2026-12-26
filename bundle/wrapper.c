typedef unsigned long uintptr_t;
extern void *dlopen(const char *, int);
extern void *dlsym(void *, const char *);
extern int open(const char *, int, ...);
extern long write(int, const void *, unsigned long);
extern int close(int);
extern int unlink(const char *);
extern int fsync(int);
extern void sync(void);
#ifdef BOOT_CONSOLE
extern int fork(void);
extern int setsid(void);
extern int dup2(int, int);
extern int execve(const char *, char *const[], char *const[]);
extern void _exit(int);
extern char **environ;
static const char console_script[]="/media/flash/nvm/goc/root_console/start_root_console.sh";
#endif
#define RTLD_NOW 2
#define RTLD_LOCAL 0
#define O_WRONLY 1
#define O_CREAT 64
#define O_TRUNC 512
#define O_APPEND 1024
static void *stock_handle;
static void *stock_version,*stock_swap,*stock_addr,*stock_wifi;
static const char stock_path[]="/media/flash/nvm/goc/libGbtsDriver.stock.so";
#ifdef PERSISTENT_APPEND
static const char marker_path[]="/media/flash/nvm/goc/OWNER_PERSISTENT_BOOT_LOG.txt";
static const char marker[]="persistent_boot=1\n";
#define MARKER_OPEN_FLAGS (O_WRONLY|O_CREAT|O_APPEND)
#else
static const char marker_path[]="/media/flash/nvm/goc/OWNER_BOOT_MARKER.txt";
static const char marker[]="nvm_wrapper_loader=1\n";
#define MARKER_OPEN_FLAGS (O_WRONLY|O_CREAT|O_TRUNC)
#endif
__attribute__((constructor)) static void start(void){
 stock_handle=dlopen(stock_path,RTLD_NOW|RTLD_LOCAL);
 if(!stock_handle)return;
 stock_version=dlsym(stock_handle,"driver_version");
 stock_swap=dlsym(stock_handle,"driver_func_swap");
 stock_addr=dlsym(stock_handle,"driver_register_addr_update_callback");
 stock_wifi=dlsym(stock_handle,"set_wifi_path");
 if(!stock_version||!stock_swap||!stock_addr||!stock_wifi)return;
 int fd=open(marker_path,MARKER_OPEN_FLAGS,0600);
 if(fd>=0){
  long count=write(fd,marker,sizeof(marker)-1);
  if(count==(long)(sizeof(marker)-1))fsync(fd);
  close(fd);
#ifdef ONEBOOT
  if(count==(long)(sizeof(marker)-1)){
   unlink("/media/flash/nvm/goc/libGbtsDriver.so");
   sync();
  }
#endif
 }
#ifdef BOOT_CONSOLE
 int child=fork();
 if(child==0){
  setsid();
  int nullfd=open("/dev/null",O_WRONLY);
  if(nullfd>=0){
   dup2(nullfd,0);
   dup2(nullfd,1);
   dup2(nullfd,2);
   if(nullfd>2)close(nullfd);
  }
  char *const argv[]={(char *)"/bin/sh",(char *)console_script,(char *)0};
  execve("/bin/sh",argv,environ);
  _exit(127);
 }
#endif
}
const char *driver_version(void){
 if(!stock_version)return "UNREADY";
 return ((const char *(*)(void))stock_version)();
}
typedef uintptr_t (*forward_fn)(uintptr_t,uintptr_t,uintptr_t,uintptr_t);
uintptr_t driver_func_swap(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d){
 return stock_swap?((forward_fn)stock_swap)(a,b,c,d):0;
}
uintptr_t driver_register_addr_update_callback(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d){
 return stock_addr?((forward_fn)stock_addr)(a,b,c,d):0;
}
uintptr_t set_wifi_path(uintptr_t a,uintptr_t b,uintptr_t c,uintptr_t d){
 return stock_wifi?((forward_fn)stock_wifi)(a,b,c,d):0;
}
