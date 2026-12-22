async function api(p,b){
  const get=async u=>{const r=await fetch(u),j=await r.json().catch(()=>({error:r.status}));if(!r.ok)throw Error(j.error||r.status);return j};
  if(!p.startsWith("/api/clips"))return get("state-"+(p.split("channel=")[1]||(b&&b.channel)||"anastube")+".json?t="+Date.now());
  const qs=b.queries.map(q=>q.trim()).filter(Boolean).slice(0,8),found=new Map(),errors=[];
  if(!qs.length)throw Error("كتب شي كلمة للبحث");
  await Promise.all(qs.map(q=>get("api/yt?when="+b.when+"&q="+encodeURIComponent(q)).then(j=>j.videos.forEach(v=>{const o=found.get(v.id);o?o.hits++:found.set(v.id,{...v,hits:1})})).catch(e=>errors.push(q+": "+e.message))));
  if(!found.size&&errors.length)throw Error(errors[0]);
  const words=[...new Set(qs.flatMap(q=>q.match(/[\p{L}\p{N}_]{4,}/gu)||[]).map(w=>w.toLowerCase()))];
  const about=/المغرب|مغربي|المغاربة|الصحراء|البوليساريو|maroc|marruecos|marroqu|morocc|sahara|sáhara|polisario/i;
  const score=v=>words.filter(w=>v.title.toLowerCase().includes(w)).length;
  const vids=[...found.values()].filter(v=>v.hits>1||score(v)).map(v=>({...v,rel:score(v)+2*about.test(v.title)})).sort((a,c)=>c.rel-a.rel||c.hits-a.hits).slice(0,30);
  const land={};await Promise.all([...new Set(vids.map(v=>v.cid).filter(Boolean))].map(c=>get("api/yt?cid="+c).then(j=>land[c]=j.country).catch(()=>{})));
  vids.forEach(v=>v.country=land[v.cid]||"unknown");
  const keep=vids.filter(v=>v.country!="Morocco");
  return {videos:keep.slice(0,25),removed:vids.length-keep.length,errors};
}
