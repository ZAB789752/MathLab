// Exercise the actual exported renderer script through DOM stubs.
// This validates behavior offline, not browser painting or full KaTeX layout.
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm');
if(!process.argv[2]) throw Error('Usage: node test_offline_ui.cjs generated.html');
const page=fs.readFileSync(process.argv[2],'utf8');
const idMap=new Map();
class Elem{
 constructor(tag){this.tagName=tag;this.children=[];this.dataset={};this.listeners={};this.attributes={};this._text='';this.classes=new Set();this.classList={add:(x)=>this.classes.add(x),toggle:(x,b)=>b?this.classes.add(x):this.classes.delete(x)}}
 set id(v){this._id=v;idMap.set(v,this)} get id(){return this._id}
 set textContent(v){this._text=String(v);this.children=[]}get textContent(){return this._text+this.children.map(x=>typeof x==='string'?x:x.textContent).join(' ')}
 append(...nodes){this.children.push(...nodes)} replaceChildren(...n){this.children=n;this._text=''}
 querySelectorAll(tag){let result=[];for(const c of this.children){if(c instanceof Elem){if(c.tagName===tag)result.push(c);result.push(...c.querySelectorAll(tag))}}return result}
 addEventListener(name,fn){this.listeners[name]=fn}setAttribute(k,v){this.attributes[k]=v}scrollIntoView(){}focus(){}
}
const doc={body:new Elem('body'),getElementById:id=>idMap.get(id),createElement:t=>new Elem(t),createElementNS:(_,t)=>new Elem(t),querySelectorAll:()=>[]};
for(const match of page.matchAll(/\bid="([^"]+)"/g)){const x=new Elem('div');x.id=match[1]}
const net=()=>{throw Error('Network attempt in offline lesson!')};
const ctx={document:doc,console,structuredClone,location:{protocol:'file:'},window:{scrollTo(){}},Math,Number,String,Object,Array,JSON,fetch:net};
vm.createContext(ctx);
const source=page.split('<script>/* EXPORT_DATA */').at(-1).split('</script>')[0];
assert(source.includes('const EXPORTED_PAPER='));vm.runInContext(source,ctx);
const result=vm.runInContext(`(() => {
 let checks=[]; checks.push(lessonExported&&learningMode&&lessonIndex===0,lessonCourse.title.startsWith('三大统计分布'),lessonCourse.status==='ai_unverified',lessonRecords.every(r=>!r.done));
 let card=$('lesson-step-1'),box=card.children.at(-1),options=box.children[2],ctrl=box.children[3],fb=box.children[4];
 checks.push(!fb.textContent.includes('回答正确'),ctrl.children[0].disabled===true);
 // Wrong option 0; generated feedback and retry.
 options.children[0].children[0].listeners.change();ctrl.children[0].onclick();
 checks.push(lessonRecords[0].attempts===1,!lessonRecords[0].done,lessonIndex===0,fb.textContent.includes('这次不对'));
 fb.children.at(-1).onclick();box=card.children.at(-1);box.children[2].children[0].value='14';box.children[2].children[0].listeners.input();box.children[3].children[0].onclick();
 checks.push(lessonRecords[0].passed,lessonRecords[0].attempts===2,!lessonRecords[0].firstCorrect,$('lessonProgressText').textContent.includes('答对 1'));
 box.children[4].children.at(-1).onclick();checks.push(lessonIndex===1);
 // Skip second; then first-attempt success in step 3.
 card=$('lesson-step-2');box=card.children.at(-1);box.children[3].children[2].onclick();checks.push(lessonRecords[1].done,!lessonRecords[1].passed);
 box.children[4].children.at(-1).onclick();checks.push(lessonIndex===2);
 card=$('lesson-step-3');box=card.children.at(-1);box.children[2].children[0].children[0].listeners.change();box.children[3].children[0].onclick();checks.push(lessonRecords[2].firstCorrect);
 box.children[4].children.at(-1).onclick();checks.push(lessonIndex===3,$('lessonThread').children.at(-1).textContent.includes('学习报告'),$('lessonThread').children.at(-1).textContent.includes('仍需复习'),$('lessonProgressText').textContent.includes('首次答对 1'));
 checks.push(Math.abs(density(0,2,4,8)-Math.exp(-1)/2)<1e-10,Math.abs(density(1,1,5,8)-density(1,-1,5,8))<1e-12);
 return checks;
})()`,ctx);
assert(result.every(Boolean),result);console.log('PASS: '+result.length+' offline exported UI checks: auto-open, no pre-answer leak, wrong feedback, independent retry, skip, final report, density math.');
