// Independent instruction model + transaction scoreboard, no RTL decoder calls.
#include "Vtb.h"
#include "verilated_vcd_c.h"
#if VM_COVERAGE
#include "verilated_cov.h"
#endif
#include <array>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
using U8 = uint8_t;
using Word = uint16_t;
using std::string;
static int sx(int x, int n) { return (x & ((1<<n)-1)) - (x & (1<<n)); }
static Word I(int op,int rd,int a,int imm){return (op<<12)|(rd<<9)|(a<<6)|(imm&63);}
static Word R(int op,int rd,int a,int b){return (op<<12)|(rd<<9)|(a<<6)|(b<<3);}
static Word S(int op,int a,int b,int imm){return R(op,(imm>>3)&7,a,b)|(imm&7);}
struct Bench {
    Vtb t;
    VerilatedVcdC wave;
    bool tracing=false;
    int time=0,cy=0,ret=0,iw=0,dw=0,loads=0,stores=0,bt=0,bn=0,mask=0;
    int resets=0,fetches=0,overlap=0,controls=0;
    int left_i=-1,left_d=-1;
    bool in_flight=false,served=false;
    U8 fetched_pc=0;
    Word fetched_word=0;
    std::mt19937 latency;
    std::array<U8,256> im{},mem{},gold{};
    std::array<U8,8> r{};
    U8 pc=0;
    string mode;
    std::ofstream log, vectors;
    Word hold_ins=0;
    U8 hold_data=0;
    Bench(int seed,string m,string trace): latency(seed),mode(m),log(trace+".retire"){
        if(!log) throw std::runtime_error("cannot create trace");
        if(mode=="zero"){
            vectors.open(trace+".vec");
            if(!vectors) throw std::runtime_error("cannot create gate replay");
        }
        if(std::getenv("WAVES")){
            t.trace(&wave,8); wave.open((trace+".vcd").c_str()); tracing=true;
        }
        for(int i=0;i<256;i++) mem[i]=gold[i]=U8(37*i+11);
        t.clk_i=0; t.rst_ni=1; t.imem_ready_i=t.dmem_ready_i=0;
        t.imem_rdata_i=0; t.dmem_rdata_i=0;
        sample();
    }
    ~Bench(){t.final();if(tracing) wave.close();}
    void sample(){ t.eval(); if(tracing) wave.dump(time); time++; }
    void edge(){ t.clk_i=1; sample(); t.clk_i=0; sample(); }
    void check(bool ok,const string& what){
        if(!ok) throw std::runtime_error(what+" cycle="+std::to_string(cy)+
             " pc="+std::to_string(pc));
    }
    void reset(){
        t.rst_ni=0; sample();
        check(!t.imem_valid_o&&!t.dmem_valid_o&&!t.dmem_we_o,"async cancel");
        edge(); r.fill(0); pc=0;
        check(!t.rf_o&&!t.imem_addr_o,"reset state");
        in_flight=served=false;
        left_i=left_d=-1;
        t.rst_ni=1; sample(); resets++;
    }
    void put(int p,Word w){ im[U8(p)]=U8(w); im[U8(p+1)]=w>>8; }
    int wait_count(){
        if(mode=="zero") return 0;
        if(mode=="one") return 1;
        if(mode=="long") return 31;
        if(mode=="random") return latency()%9;
        throw std::runtime_error("bad mode");
    }
    Word word(U8 addr) const { return im[addr] | (im[U8(addr+1)]<<8); }
    void image(std::initializer_list<Word> code){
        im.fill(0);
        int p=0;
        for(Word w:code){put(p,w);p+=2;}
    }
    // Only draw latency once per transaction. The last instruction is drained
    // with no additional fetch accepted beyond the benchmark boundary.
    bool ready(bool valid, int& left, bool idle){
        if(!valid) return idle;
        if(left<0) left=wait_count();
        return left--==0;
    }
    // CPU state is never used to choose the expected instruction.
    void tick(int goal,bool block_i=false,bool block_d=false){
        check(cy<500000,"timeout");
        bool iv=t.imem_valid_o, dv=t.dmem_valid_o;
        U8 ia=t.imem_addr_o, da=t.dmem_addr_o;
        bool drain=(fetches>=goal);
        t.imem_ready_i=!block_i && !drain && ready(iv,left_i,(cy&1)||mode=="zero");
        t.dmem_ready_i=!block_d && ready(dv,left_d,!(cy&1)||mode=="zero");
        bool fi=iv && t.imem_ready_i, fd=dv && t.dmem_ready_i;
        t.imem_rdata_i=fi?word(ia):Word(cy*197+7);
        t.dmem_rdata_i=fd?mem[da]:U8(cy*89+5);
        sample();
        check(iv==t.imem_valid_o && dv==t.dmem_valid_o && !(iv&&dv),"request changed");
        // For activity estimation only: a zero-wait memory holds its last
        // read outside transactions. Main RTL testing still poisons idle data.
        if(vectors.is_open()){
            if(fi) hold_ins=t.imem_rdata_i;
            if(fd && !t.dmem_we_o) hold_data=t.dmem_rdata_i;
            vectors<<int(t.imem_ready_i)<<" "<<int(t.dmem_ready_i)<<" "<<hold_ins<<" "
                   <<int(hold_data)<<" "<<iv<<" "<<int(ia)<<" "<<dv<<" "<<int(da)
                   <<" "<<int(t.dmem_we_o)<<" "<<int(t.dmem_wdata_o)<<"\n";
        }
        if(iv && !fi && !drain) iw++;
        if(dv && !fd) dw++;
        Word w=word(pc);
        int op=w>>12, rd=(w>>9)&7, off=sx((rd<<3)|(w&7),5);
        U8 a=r[(w>>6)&7], b=r[(w>>3)&7], old=pc;
        U8 addr=a+(op==8?sx(w,5):off);
        bool commit=t.retire_o;
        if(dv){
            check(in_flight && !served && (op==8 || op==9),"extra DMEM request");
            check(t.dmem_we_o==(op==9) && da==addr,"DMEM command");
            if(op==9) check(t.dmem_wdata_o==b,"store data");
        }
        if(fd){
            served=true;
            if(op==9){
                check(commit,"store without retirement");
                mem[da]=t.dmem_wdata_o; stores++;
            }else loads++;
        }
        check(bool(t.write_o)==(commit && (op<=5 || op==8)),"RF enable");
        if(commit){
            check(in_flight && fetched_pc==pc && fetched_word==w,"fetch/retire order");
            check(t.pc_o==pc && t.instr_o==w,"retiring PC or opcode");
            check(served==(op==8 || op==9),"missing memory transfer");
            pc+=2; mask|=1<<op;
            switch(op){
                case 0: r[rd]=a+b; break;
                case 1: r[rd]=a-b; break;
                case 2: r[rd]=sx(a,7)<sx(b,7); break;
                case 3: r[rd]=a+sx(w,5); break;
                case 4: r[rd]=a&b; break;
                case 5: r[rd]=a|b; break;
                case 8: r[rd]=gold[addr]; break;
                case 9: gold[addr]=b; break;
                case 10:
                    controls++;
                    if(a==b){pc=old+off; bt++;}else bn++;
                    break;
                case 11: controls++; pc=U8(w); break;
                default: break; // reserved encoding
            }
            if(t.write_o) check(t.write_addr_o==rd && t.write_data_o==r[rd],"RF write");
            check(t.next_pc_o==pc,"next PC");
            in_flight=served=false;
            ret++;
        }
        if(iv) check(!in_flight && ia==pc,"unexpected IF request");
        if(fi){
            fetched_pc=ia; fetched_word=word(ia);
            in_flight=true; fetches++;
            if(commit) overlap++;
        }
        cy++; edge();
        for(int i=0;i<8;i++) check(U8(t.rf_o>>(8*i))==r[i],"RF "+std::to_string(i));
        check(mem==gold,"RAM state");
        if(commit) log<<int(old)<<' '<<w<<' '<<int(pc)<<' '<<t.rf_o<<' '<<loads<<' '<<stores
                     <<' '<<((op==8 || op==9)?int(addr):-1)<<' '<<(op==9?int(b):-1)<<'\n';
    }
    void execute(int count){
        int stop=ret+count, goal=fetches+count;
        while(ret<stop) tick(goal);
        check(!in_flight && fetches==goal,"end of program");
    }
    void run(string workload,int seed){
        reset();
        if(workload=="reset"){
            tick(100,true); reset(); // unfinished IF
            image({I(3,1,0,13),S(9,0,1,-1)});
            for(int n=0;!t.dmem_valid_o;n++){check(n<120,"SB timeout"); tick(100);}
            tick(100,false,true); tick(100,false,true); reset();
            check(!stores && mem[255]==U8(37*255+11),"cancel SB");
            image({I(8,1,0,7)});
            for(int n=0;!t.dmem_valid_o;n++){check(n<120,"LB timeout"); tick(100);}
            tick(100,false,true); reset();
            check(!loads,"cancel LB");
            image({I(3,0,0,-1),S(9,0,0,0)});
            execute(2); reset();
            image({I(8,2,0,-1)}); execute(1);
            check(r[2]==255,"committed store lost on reset");
        }else if(workload=="directed"){
            image({I(3,1,0,-32),I(3,2,0,31),R(2,3,1,2),R(0,4,1,2),
                   R(1,5,2,1),R(4,6,1,2),R(5,7,1,2),S(9,0,2,-1),I(8,6,0,-1),
                   S(10,6,2,4),S(9,0,1,7),S(10,1,2,4),I(3,0,0,1),
                   0x6000,0x7000,0xc000,0xd000,0xe000,0xf000,0xb0ff});
            // J 0xff: the high byte at address 0 is also the first instruction's low byte.
            im[255]=0x40; execute(20);
            check(stores==1 && r[0]==1,"wrong path or r0");
        }else if(workload=="offsets"){
            for(int k=-32;k<=31;k++){
                if(k!=-32) reset();
                image({I(3,2,0,k),S(9,0,2,k),I(8,3,0,k),S(10,2,3,k)});
                execute(4);
            }
        }else if(workload=="hazards"){
            image({I(3,1,0,12),R(0,2,1,1),S(9,0,2,3),I(8,3,0,3),
                   S(9,0,3,4),I(8,4,0,4),R(1,5,4,2),S(10,5,0,4),
                   S(9,0,1,0),0xb016,S(9,0,1,1),I(3,0,0,-1),S(10,0,0,-24)});
            execute(11);
            check(stores==2 && r[0]==255 && pc==0,"RAW or control hazard");
        }else if(workload=="boundary"){
            // Identical next PC for taken +2 and fall-through. Direction still
            // changes the IF schedule. Include consecutive memory operations.
            image({I(3,1,0,7),S(10,0,1,2),S(10,1,1,2),S(9,0,1,15),
                   I(8,2,0,15),S(9,0,2,-32),I(8,0,0,-32),S(10,0,1,4),
                   S(9,0,2,5),R(1,3,2,0),S(10,3,1,2)});
            execute(10);
            check(r[0]==7 && !r[3] && bt==2 && bn==2 && stores==2 && loads==2,
                  "branch direction or consecutive transfers");
        }else if(workload=="alu"){
            for(int p=0;p<256;p+=2) put(p,I(3,0,0,1));
            execute(1024);
        }else if(workload=="mixed"){
            std::mt19937 ins(seed);
            // Immutable image. Forward skips avoid tiny accidental random loops.
            for(int p=0;p<256;p+=2){
                int ops[]={0,1,2,3,4,5,8,9,10,11};
                int op=ops[ins()%10];
                Word w=(op<<12)|(ins()&4095);
                if(op==10) w=S(10,(w>>6)&7,(w>>3)&7,4);
                if(op==11) w=0xb000|U8(p+6);
                put(p,w);
            }
            execute(1000);
        }else if(workload=="smoke"){
            std::ifstream file("dv/programs/smoke.hex");
            int p=0; unsigned w;
            while(file>>std::hex>>w){put(p,w);p+=2;}
            check(p==14,"smoke program");
            execute(70);
        }else throw std::runtime_error("unknown workload");
        std::cout<<"RESULT "<<cy<<" "<<ret<<" "<<iw<<" "<<dw<<" "<<loads<<" "<<stores
                 <<" "<<bt<<" "<<bn<<" "<<mask<<" "<<resets<<" "<<overlap<<" "<<controls<<"\n";
    }
};
int main(int argc,char** argv){
    Verilated::commandArgs(argc,argv); Verilated::traceEverOn(true);
    if(argc!=5) return 2;
    try{int seed=std::stoi(argv[3]);Bench b(seed,argv[2],argv[4]);b.run(argv[1],seed);
#if VM_COVERAGE
        if(const char* path=std::getenv("RV8_COVERAGE_FILE")) VerilatedCov::write(path);
#endif
    }
    catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
    return 0;
}
