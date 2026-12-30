/* 全台總覽:待售新成屋資料抓取(在瀏覽器裡跑)。
   內政部不動產資訊平台會拒絕 GitHub Actions 的連線(Request Rejected)，雲端工作環境也連不到，
   所以要用世杰電腦的內建瀏覽器:先開 https://pip.moi.gov.tw/Publicize/Info/E1040 ，
   再用 javascript_tool 執行這一段(約 30 秒、1,564 次查詢)，會把 moi_surplus_<日期>.json 存到「下載」資料夾。
   之後 stage 進工作環境，交給 lvr/tw/build_surplus.py。
   現行方法 F01=DataGroup4,F02=<季>,F03=<縣市>;原方法 F01=DataGroup2,F02=<年3碼>,F03=<季>,F04=<縣市>(99～109 年)。 */
const tok=document.querySelector('input[name=__RequestVerificationToken]').value;
const q=async o=>{for(let i=0;i<3;i++){try{const fd=new URLSearchParams({F01:'',F02:'',F03:'',F04:'',F05:'',F06:'',...o,__RequestVerificationToken:tok});
  const r=await fetch('/Publicize/Info/E1040',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:fd});
  const ct=r.headers.get('content-type')||'';const t=await r.text();if(/csv/.test(ct))return t.replace(/^\ufeff/,'');}catch(e){}
  await new Promise(r=>setTimeout(r,1500));}return 'ERR';};
const quarters=[...document.querySelectorAll('#q6_ddate_sel option')].map(o=>o.value).filter(v=>/^\d{3}Q[1-4]$/.test(v)).sort();
const cities=[...document.querySelectorAll('#q6_city_sel option')].filter(o=>o.value).map(o=>[o.value,o.text.trim()]);
const jobs=[];
for(const s of quarters)for(const [c] of cities)jobs.push(['new',s,c,{F01:'DataGroup4',F02:s,F03:c}]);
for(let y=99;y<=109;y++)for(let k=1;k<=4;k++)for(const [c] of cities)jobs.push(['old',y+'Q'+k,c,{F01:'DataGroup2',F02:String(y).padStart(3,'0'),F03:String(k),F04:c}]);
const total=jobs.length,res={new:{},old:{},cities,quarters,fetched:new Date().toISOString()},err=[];
async function w(){while(jobs.length){const j=jobs.shift();const t=await q(j[3]);if(t==='ERR')err.push(j.slice(0,3).join(' '));else((res[j[0]][j[1]]=res[j[0]][j[1]]||{})[j[2]]=t);}}
await Promise.all([w(),w(),w(),w()]);
if(!err.length){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(res)],{type:'application/json'}));
  a.download='moi_surplus_'+new Date().toISOString().slice(0,10).replace(/-/g,'')+'.json';document.body.appendChild(a);a.click();a.remove();}
({total,errN:err.length,err:err.slice(0,10),quarters:quarters.length,newQ:Object.keys(res.new).length,oldQ:Object.keys(res.old).length});
