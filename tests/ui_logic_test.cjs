// Test real UI script against a minimal DOM stub. Browser test is separately available.
const assert=require("node:assert/strict"), fs=require("node:fs"), vm=require("node:vm"), path=require("node:path");
const page=fs.readFileSync(path.join(__dirname,"../static/index.html"),"utf8");
const idMap=new Map();
class Elem{
 constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.listeners={};this.attributes={};this._text="";this.classes=new Set();this.classList={add:(x)=>this.classes.add(x),toggle:(x,b)=>b?this.classes.add(x):this.classes.delete(x)}}
 set id(v){this._id=v;idMap.set(v,this)} get id(){return this._id}
 set textContent(v){this._text=String(v);this.children=[]} get textContent(){return this._text+this.children.map(x=>typeof x==="string"?x:x.textContent).join(" ")}
 append(...nodes){this.children.push(...nodes)} replaceChildren(...n){this.children=n;this._text=""}
 querySelectorAll(tag){const result=[];for(const c of this.children){if(c instanceof Elem){if(c.tagName===tag)result.push(c);result.push(...c.querySelectorAll(tag))}}return result} addEventListener(name,fn){this.listeners[name]=fn} setAttribute(k,v){this.attributes[k]=v} scrollIntoView(){} focus(){}
}
const doc={body:new Elem("body"),getElementById:id=>idMap.get(id),createElement:t=>new Elem(t),createElementNS:(_,t)=>new Elem(t),querySelectorAll:()=>[]}
for(const match of page.matchAll(/\bid="([^"]+)"/g)){const x=new Elem("div");x.id=match[1]}
const context={document:doc,console,structuredClone,location:{protocol:"file:"},window:{scrollTo(){}},Math,Number,String,Object,Array,JSON};
vm.createContext(context);
const source=page.split("<script>").at(-1).split("</script>")[0];vm.runInContext(source,context);
const result=vm.runInContext(`(() => {
 let checks=[];
 for (const angle of [0,45,90,160,270,360]) { let d=draw("ellipse",{a:5,b:4},angle);checks.push(d.metrics.at(-1)[1]==="10.00") }
 for (const p of [0,.5,1]) { let d=draw("binomial",{n:5,p:.5,k:2},p);checks.push(p===.5?d.metrics.at(-1)[1]==="31.25%":d.metrics.at(-1)[1]==="0.00%")}
 checks.push(draw("circle_chord",{r:5,k:3},3).metrics.at(-1)[1]==="8.00");
 checks.push(draw("circle_chord",{r:5,k:3},5).metrics.at(-1)[1]==="0.00");
 checks.push(draw("quadratic",{a:1,b:-4,c:3,x:2},2).metrics[1][1]==="-1.00");
 checks.push(draw("parabola_tangent",{p:2,x:2},2).metrics[2][1]==="1.00");
 checks.push(checked({type:"script",params:{}})===null);
 checks.push(checked({type:"ellipse",params:{a:4,b:5}})===null);
 const testWidget=widget({type:"ellipse",params:{a:5,b:4}});
 const input=testWidget.children[1].children[1].children[1];
 input.value=90; input.listeners.input();
 checks.push(testWidget.textContent.includes("10.00"));
 testWidget.children[2].children[0].onclick();
 checks.push(input.value===45);
 selectQ("4",false);checks.push(document.getElementById("target").textContent==="第4题");
 return checks;
})()`,context);
assert(result.every(Boolean),result);
assert.equal(idMap.get("thread").children.length,6);
assert.equal(idMap.get("nav").children.length,5);
assert.equal(idMap.get("mobileNav").children.length,6);
console.log("PASS: "+result.length+" UI logic checks and five rendered question cards (DOM stub).");
const chemistry=vm.runInContext(`(() => {
 let c=[];
 const p={acid_ml:20,acid_m:.1,base_m:.1};
 c.push(Math.abs(phAt(p,0)-1)<1e-8);
 c.push(Math.abs(phAt(p,10)-1.47712125472)<1e-8);
 c.push(Math.abs(phAt(p,20)-7)<1e-8);
 c.push(phAt(p,25)>12);
 let e=equilibriumAt({total:1},4);c.push(e.a===.2&&e.b===.8);
 c.push(atomCounts(4,3,2).ok&&!atomCounts(1,1,1).ok);
 c.push(atomCounts(8,6,4).ok&&gcd(gcd(8,6),4)===2);
 let r=ratesAt({c0:2,ratio:.6},2);c.push(Math.abs(r.rate-.288)<1e-9);
 c.push(checked({type:"molecule",params:{species:1.5}})===null);
 setSubject("chemistry");c.push(state.questions.length===7,document.getElementById("target").textContent==="第1题");
 for(const q of CHEM_SAMPLE.questions){const w=checked(q.widget);c.push(!!w);const ui=chemWidget(w);c.push(ui.children[1].children[0].children[0].innerHTML.length>25);}
 const balance=chemWidget({type:"balance_oxide",params:{metal:0}});
 const ctr=balance.children[1].children[1].children[0];
 for(const [i,v] of [4,3,2].entries()){const input=ctr.children[i].children[1];input.value=v;input.listeners.input()}
 c.push(balance.textContent.includes("最简配平"));
 balance.children[2].children[0].onclick();c.push(balance.textContent.includes("未配平"));
 setSubject("math");c.push(state.questions.length===5);
 return c;
})()`,context);
assert(chemistry.every(Boolean),chemistry);
console.log("PASS: "+chemistry.length+" chemistry checks including 7 visible component structures and subject switching (DOM stub).");

const micro=vm.runInContext(`(() => {
 let checks=[]; const step=DISTRIBUTION_COURSE.steps[0];
 checks.push(validateLessonCourse(DISTRIBUTION_COURSE));checks.push(!validateLessonCourse({title:'bad',steps:[]}));
 checks.push(lessonGrade(step.quiz,1),!lessonGrade(step.quiz,0),!lessonGrade(step.quiz,'1'));
 checks.push(lessonGrade(step.retry,'7'),!lessonGrade(step.retry,'7x'),!lessonGrade(step.retry,''),!lessonGrade(step.retry,'Infinity'));
 checks.push(!distributionParams({type:'distribution_pdf',params:{family:1,df1:0,df2:6}}));
 // Numerical check against closed forms, and normalized density via quadrature on a broad domain.
 checks.push(Math.abs(density(0,2,4,8)-Math.exp(-1)/2)<1e-10);
 checks.push(Math.abs(density(1,1,5,8)-density(1,-1,5,8))<1e-12);
 for(const [f,a,b,lo,hi] of [[0,6,8,0,100],[1,8,8,-50,50],[2,5,10,0,100]]){const n=30000,h=(hi-lo)/n;let sum=0;for(let i=0;i<n;i++)sum+=density(f,lo+(i+.5)*h,a,b)*h;checks.push(Math.abs(sum-1)<.0001)}
 setLearningMode(true);startLesson(DISTRIBUTION_COURSE,'三大统计分布');checks.push(lessonIndex===0,lessonRecords.every(r=>!r.done));
 // Simulate selecting the wrong choice. No fake advancement; then take a remedial problem.
 let card=document.getElementById('lesson-step-1'),box=card.children.at(-1),options=box.children[2],ctrl=box.children[3],fb=box.children[4];
 checks.push(!fb.textContent.includes('回答正确'),ctrl.children[0].disabled===true);
 options.children[0].children[0].listeners.change();ctrl.children[0].onclick();checks.push(lessonRecords[0].attempts===1,!lessonRecords[0].done,lessonIndex===0,fb.textContent.includes('这次不对'));
 fb.children.at(-1).onclick();box=card.children.at(-1);box.children[2].children[0].value='7';box.children[2].children[0].listeners.input();box.children[3].children[0].onclick();checks.push(lessonRecords[0].passed,lessonRecords[0].attempts===2,!lessonRecords[0].firstCorrect,document.getElementById('lessonProgressText').textContent.includes('答对 1'));
 box.children[4].children.at(-1).onclick();checks.push(lessonIndex===1);
 card=document.getElementById('lesson-step-2');box=card.children.at(-1);box.children[3].children[2].onclick();checks.push(lessonRecords[1].done,!lessonRecords[1].passed);
 box.children[4].children.at(-1).onclick();checks.push(lessonIndex===2);
 const saved=lessonIndex;setLearningMode(false);setLearningMode(true);checks.push(lessonIndex===saved,state.questions.length===5);
 return checks;
})()`,context);
assert(micro.every(Boolean),micro);console.log('PASS: '+micro.length+' micro-course checks (validation, PDFs, real answer state, wrong/retry/skip, and mode memory).');
assert.deepEqual([...vm.runInContext(`(() => {
 const item={answer:'0.4'};
 return [studyResult(item,'0.5'),studyResult(item,'0.4'),studyResult({...item},'.4')];
})()`,context)],['再想一想','答对了 · 非首次独立作答','首次作答正确']);

const small=vm.runInContext('draw("binomial",{n:1,k:1},.004).metrics',context);
assert.equal(Number(small[1][1]),.004);
assert.equal(small[2][1],"0.40%");
const tail=vm.runInContext('draw("binomial",{n:12,k:12},.01).metrics',context);
assert.equal(parseFloat(tail[2][1]),1e-22);
const underflow=vm.runInContext('draw("binomial",{n:12,k:12},1e-30).metrics',context);
assert.equal(underflow[2][1],"1.000e-358%");
console.log("PASS: 4 small-probability display checks.");

for(const input of ["1/2","０．５","2 / 4","−1/-2","50%","½"]){
 const [n,d]=context.reviewRatio(input);
 assert.equal(2n*n,d);
}
for(const input of ["","0/0","1/0","2e4","Infinity","1/2/3","2+2","1 2","1½","²"])
 assert.equal(context.reviewRatio(input),null);
for(const id of ["area","t","chi","point","pair","f"]){
 for(const hard of [0,1])for(let i=0;i<24;i++){
   const task=context.reviewTask(id,hard,i);
   assert.ok(context.reviewRatio(task[3]));
 }
}
console.log("PASS: exact numeric review input and 288 exercise configurations.");
