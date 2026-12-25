// Headless DOM shim for frontend event/data-flow checks; NOT a visual browser test.
const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const BASE=process.env.GEORAG_TEST_URL||'http://127.0.0.1:8876/';
const html=fs.readFileSync('static/index.html','utf8');
const nodes=new Map(),groups={};let currentDynamic=new Set(), prints=0;
const noop=()=>{},ctx=new Proxy({}, {get:(o,k)=>o[k]??noop,set:(o,k,v)=>(o[k]=v,true)});
class Elem{
 constructor(id,dataset={}){this.id=id;this.dataset=dataset;this.textContent='';this._html='';this.value='';this.checked=false;this.disabled=false;this.tagName='DIV';this.events={};this.classList={toggle:noop,remove:noop,add:noop};}
 get innerHTML(){return this._html}
 set innerHTML(v){this._html=v;if(this.id==='panel'){for(const x of currentDynamic)nodes.delete(x);currentDynamic.clear()}for(const m of v.matchAll(/\bid="([^"]+)"/g)){if(!nodes.has(m[1]))nodes.set(m[1],new Elem(m[1]));if(this.id==='panel'||this.id==='parcelResults'||this.id==='spatialEvidence'||this.id==='evidenceResults')currentDynamic.add(m[1])}}
 getContext(){return ctx}
 getBoundingClientRect(){return {x:0,y:0,left:0,top:0,width:900,height:560}}
 addEventListener(k,f){this.events[k]=f}
 setPointerCapture(){}
 showModal(){this.open=true}
 close(){this.open=false}
 click(){}
}
for(const m of html.matchAll(/\bid="([^"]+)"/g))nodes.set(m[1],new Elem(m[1]));
for(const type of ['year','layer','tab','base']){
 groups[type]=Array.from(html.matchAll(new RegExp('data-'+type+'="([^"]+)"','g'))).map(m=>new Elem(type+'-'+m[1],{[type]:m[1]}))
}
const all=(s)=>{let m=s.match(/^\[data-(year|layer|tab|base)\]$/);return m?groups[m[1]]:[]}
const one=(s)=>{let m=s.match(/^\[data-(year|layer|tab|base)="([^"]+)"\]$/);if(m)return groups[m[1]].find(x=>x.dataset[m[1]]===m[2]);if(s==='#draw span')return nodes.get('drawLabel')||nodes.set('drawLabel',new Elem('drawLabel')).get('drawLabel');if(s[0]==='#')return nodes.get(s.slice(1))||null;return null};
nodes.get('lat').value='16.5062';nodes.get('lon').value='80.6483';
nodes.get('clipUrban').checked=true;nodes.get('opacity').value='80';
const doc={querySelector:one,querySelectorAll:all,addEventListener:noop,createElement:()=>new Elem('a')};
const c={console,document:doc,window:{devicePixelRatio:1,print:()=>prints++},fetch:(p,opts)=>fetch(new URL(p,BASE),opts),Image:class{constructor(){this.complete=true;this.naturalWidth=693}},ResizeObserver:class{constructor(cb){this.cb=cb}observe(){}},setInterval,clearInterval,setTimeout,URL,Blob};
vm.createContext(c);vm.runInContext(fs.readFileSync('static/app.js','utf8'),c);
const wait=async(test,ms=4000)=>{for(let n=0;n<ms/40;n++){if(test())return;await new Promise(r=>setTimeout(r,40))}throw Error('Timed out: '+test)}
const panel=()=>nodes.get('panel').innerHTML, qc=()=>nodes.get('footerStatus').textContent;
const tab=t=>groups.tab.find(x=>x.dataset.tab===t).onclick();
(async()=>{
 await wait(()=>panel().includes('Urban binary analysis'));assert(panel().includes('98.1%'));console.log('PASS INITIAL LOAD, 2025 coverage and urban analysis');
 nodes.get('gotoForm').onsubmit({preventDefault:noop});await wait(()=>nodes.get('aoiHint').textContent.includes('AOI selected'));assert(qc().includes('Analysis ready'));console.log('PASS coordinate AOI');
 groups.year.find(x=>x.dataset.year==='2020').onclick();await wait(()=>panel().includes('Selected area · 2020'));console.log('PASS year switch');
 tab('change');assert(panel().includes('Comparison window'));let range=nodes.get('changeRange');range.onchange({target:{value:'2020_2025'}});assert(panel().includes('New built-up cells'));assert(nodes.get('legend').innerHTML.includes('2020–2025'));console.log('PASS change range and map legend');
 tab('environment');assert(panel().includes('GIS constraints'));console.log('PASS environmental view');
 tab('models');assert(panel().includes('90.36%'));assert(panel().includes('90.00%'));assert(panel().includes('89.23%'));console.log('PASS actual model comparison');
 tab('evidence');nodes.get('ask').value='water buffer planning';await nodes.get('askBtn').onclick();assert(nodes.get('evidenceResults').innerHTML.includes('Retrieved passages'));console.log('PASS regulatory retrieval');
 tab('parcel');await nodes.get('demoParcel').onclick();assert(nodes.get('parcelResults').innerHTML.includes('Graph discrepancies'));assert(nodes.get('parcelResults').innerHTML.includes('Registration and revenue record comparison'));console.log('PASS parcel geometry, graph and record details');
 nodes.get('printParcel').onclick();assert(nodes.get('reportDialog').open);assert(nodes.get('reportContent').innerHTML.includes('Land parcel discrepancy assessment'));nodes.get('reportClose').onclick();assert(!nodes.get('reportDialog').open);console.log('PASS printable parcel report');
 tab('reports');nodes.get('printArea').onclick();assert(nodes.get('reportContent').innerHTML.includes('Geospatial land-use assessment'));nodes.get('reportPrint').onclick();assert.equal(prints,1);nodes.get('reportClose').onclick();console.log('PASS printable area evidence report');
 tab('monitor');nodes.get('showWhole').onclick();assert(nodes.get('legend').innerHTML.includes('full view'));nodes.get('showWhole').onclick();assert(nodes.get('legend').innerHTML.includes('AOI only'));console.log('PASS urban clipping controls');
 console.log('ALL FRONTEND LOGIC CHECKS PASSED (DOM shim; real browser visual QA not performed).')
})().catch(e=>{console.error(e);process.exitCode=1});
