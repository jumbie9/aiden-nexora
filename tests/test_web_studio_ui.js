const assert=require('assert'),vm=require('vm'),fs=require('fs');
const code=fs.readFileSync('static/app.js','utf8');
const functions=code.slice(code.indexOf('function attachWebsite('),code.indexOf('function attachFreshness('));
const elements=[];
function element(tag){const node={tag,children:[],attrs:{},textContent:'',disabled:false,open:false,append(...xs){this.children.push(...xs)},setAttribute(k,v){this.attrs[k]=v}};elements.push(node);return node}
const content='<!doctype html><h1>Hello World!</h1>';let copied='',notices=[],fetches=[];
const sandbox={document:{createElement:element},notice:s=>notices.push(s),navigator:{clipboard:{writeText:async t=>copied=t}},fetch:async(url,opts)=>{fetches.push([url,opts]);return{ok:true,text:async()=>content}}};
vm.createContext(sandbox);vm.runInContext(functions,sandbox);
(async()=>{
 const target=element('div'),id='a'.repeat(32)+'.html',url='/api/artifacts/'+id;
 sandbox.attachArtifacts(target,[{name:'Aiden-website.html',url,format:'html'},{url:'https://evil.example/'+id},{url:'/api/artifacts/'+id+'?x=1'},{name:'Aiden-report.pdf',url:'/api/artifacts/'+'b'.repeat(32)+'.pdf'}]);
 const panel=target.children[0],frame=panel.children[1],details=panel.children[2];
 assert.equal(panel.className,'web-preview');assert.equal(frame.tag,'iframe');
 assert.equal(frame.attrs.sandbox,'');assert.equal(frame.attrs.referrerpolicy,'no-referrer');
 assert.equal(frame.src,'/api/website-preview/'+id);
 assert.equal(panel.children[0].children[1].href,url);
 assert.equal(panel.children[0].children[1].download,'Aiden-website.html');
 assert.equal(target.children.length,2,'Only valid HTML and PDF should render');
 assert.equal(target.children[1].children.length,1);
 assert.equal(fetches.length,0);
 details.open=true;await details.ontoggle();
 assert.equal(details.children[2].textContent,content);
 assert.equal(fetches.length,1);assert.equal(fetches[0][0],url);
 assert.equal(fetches[0][1].credentials,'same-origin');
 await details.children[1].onclick();assert.equal(copied,content);
 await details.ontoggle();assert.equal(fetches.length,1);
 const history=element('div');sandbox.attachArtifacts(history,[{url}]);assert.equal(history.children[0].children[1].src,frame.src);
 console.log('PASS: inline sandbox attributes, strict artifact URLs, lazy text-only HTML source, copy/download, history-compatible preview (simulated DOM).');
})().catch(e=>{console.error(e);process.exit(1)});
