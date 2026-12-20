stub = '<script>window.supabase={createClient:function(){var u={id:"u1",email:"avad3n@mail.instinct.com",user_metadata:{display_name:"Per Ankh Agent"}};var q=function(){var o={select:function(){return o},eq:function(){return o},maybeSingle:function(){return Promise.resolve({data:null})},update:function(){return o},upsert:function(){return Promise.resolve({})},then:function(r){return Promise.resolve({data:[]}).then(r)}};return o};return {auth:{getSession:function(){return Promise.resolve({data:{session:{user:u}}})},onAuthStateChange:function(){return {data:{subscription:{unsubscribe:function(){}}}}},signOut:function(){return Promise.resolve({})}},from:function(){return q()},storage:{from:function(){return {upload:function(){return Promise.resolve({})},getPublicUrl:function(){return {data:{publicUrl:""}}}}}}};}};</script>\n'
for src, dst in [('index.html','__t-home.html'), ('kings/001-narmr/index.html','__t-king.html'), ('sites/01-hdbh-algyzh/index.html','__t-site.html')]:
    s = open(src, encoding='utf-8').read()
    i = s.find('<script src="/assets/pa-auth.js"')
    assert i > 0, src
    open(dst, 'w', encoding='utf-8').write(s[:i] + stub + s[i:])
print('stub pages written')
