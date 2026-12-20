import sys
mode = sys.argv[1] if len(sys.argv)>1 else 'late-throw'
PAGES = [('index.html','__t-home.html'),
         ('kings/001-narmr/index.html','__t-king.html'),
         ('sites/01-hdbh-algyzh/index.html','__t-site.html'),
         ('eras/03-aldwlh-alqdymh/index.html','__t-era.html'),
         ('academy/index.html','__t-acad.html')]
throw_roles = 'true' if 'throw' in mode else 'false'
late = 'true' if 'late' in mode else 'false'
stub = """<script>window.__stubMode="MODEHERE";
window.supabase={createClient:function(){
 var t0=Date.now();
 var u={id:"u1",email:"avad3n@mail.instinct.com",user_metadata:{display_name:"Per Ankh Agent"}};
 var cbs=[];
 var sess=function(){ var ready = LATE ? (Date.now()-t0)>=5500 : true; return {data:{session: ready?{user:u}:null}}; };
 var q=function(name){var o={
   select:function(){return o}, eq:function(){return o}, order:function(){return o}, update:function(){return o},
   upsert:function(){return Promise.resolve({})},
   maybeSingle:function(){
     if(name==='user_roles' && THROW){return Promise.reject(new Error('injected: user_roles read failed'))}
     if(name==='profiles'){return Promise.resolve({data:{display_name:"Per Ankh Agent",bio:"",avatar_url:null,avatar_approved:true,is_public:true}})}
     return Promise.resolve({data:null})},
   then:function(r){return Promise.resolve({data:[]}).then(r)}};
  return o};
 return {auth:{
   getSession:function(){return Promise.resolve(sess())},
   onAuthStateChange:function(cb){cbs.push(cb);
     if(LATE){ setTimeout(function(){ cbs.forEach(function(f){ try{f('SIGNED_IN',{user:u})}catch(e){} }); }, 5600); }
     return {data:{subscription:{unsubscribe:function(){}}}}},
   signOut:function(){return Promise.resolve({})}},
  from:function(n){return q(n)},
  storage:{from:function(){return {upload:function(){return Promise.resolve({})},getPublicUrl:function(){return {data:{publicUrl:""}}}}}}};
}};</script>
"""
stub = stub.replace('LATE', late).replace('THROW', throw_roles).replace('MODEHERE', mode)
for src,dst in PAGES:
    s=open(src,encoding='utf-8').read()
    i=s.find('<script src="/assets/pa-auth.js"')
    assert i>0, src
    open(dst,'w',encoding='utf-8').write(s[:i]+stub+s[i:])
print('stub pages written, mode='+mode)
