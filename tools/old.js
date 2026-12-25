/* node tools/old.js <in.js> <out.js> [game]: современный код -> ES5. С game добавляет core-js и заплатки из tools/old-shims.js */
const ts=require('typescript'),fs=require('fs'),path=require('path'),{minify}=require('terser');
const [,,src,out,game]=process.argv;
const es5=code=>{const r=ts.transpileModule(code,{reportDiagnostics:true,compilerOptions:{target:ts.ScriptTarget.ES5,module:ts.ModuleKind.CommonJS,downlevelIteration:true,removeComments:true,alwaysStrict:false}});
 const e=(r.diagnostics||[]).filter(d=>d.category===1);if(e.length)throw Error(e.map(d=>ts.flattenDiagnosticMessageText(d.messageText,'\n')).join('; '));return r.outputText};
(async()=>{let code=es5(fs.readFileSync(src,'utf8'));
 if(game){const core=await require('core-js-builder')({targets:{chrome:'37',ios:'10'},modules:[/^es\.(symbol$|symbol\.(iterator|async-iterator|description)|object\.(assign|entries|values|from-entries|to-string)|array\.(from|of|find|find-index|find-last|find-last-index|includes|fill|iterator|flat|flat-map|concat|slice|splice|map|filter|for-each|some|every|index-of|reduce|join|sort)|string\.(includes|starts-with|ends-with|pad-start|repeat|iterator|trim|replace|match|split)|regexp\.(exec|to-string|flags|test)|function\.name|number\.(constructor|is-finite|is-integer|is-nan)|promise|map|set|weak-map|math\.(sign|trunc|hypot|log2))/,'web.dom-collections.for-each','web.dom-collections.iterator'],minify:false});
  code=core+'\n;'+fs.readFileSync(path.join(__dirname,'old-shims.js'),'utf8')+'\n;'+code}
 const m=await minify(code,{ecma:5,safari10:true,ie8:false,compress:false,mangle:false,format:{comments:false,ascii_only:false}});fs.writeFileSync(out,m.code+'\n')})().catch(e=>{console.error(String(e.stack||e));process.exit(1)});
