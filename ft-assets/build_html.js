// ===== FT · Gerar Ficha — nó "Build HTML" (TEMPLATE FIEL) =====
// Cole TODO este conteúdo no campo jsCode do nó "Build HTML".
// Lê: Parse Nekt (produto), Get Ficha (cadastro da tela), Parse Cartela (cores do ERP), Get Cor Img (figuras das cores).
// Assets servidos pelo workflow "FT · Asset Store" (webhook /ft-asset).

const BASE = 'https://soultextil.app.n8n.cloud/webhook/ft-asset?name=';

const p    = $('Parse Nekt').first().json;
const fich = ($('Get Ficha').first().json) || {};

function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');}
function cleanNome(d){return String(d||'').replace(/#/g,'').replace(/\s+/g,' ').trim().toUpperCase();}

// ---- campos (Nekt + ft_fichas) ----
const cod   = p.codproduto || '';
const nome  = fich.nome_exibicao ? fich.nome_exibicao : cleanNome(p.descricao);
const comp  = String(p.composicao||'').toUpperCase();
const larg  = Number(p.largramada)>0 ? (Number(p.largramada)/100).toFixed(2).replace('.',',')+'m' : '';
const gram  = Number(p.gramramada)>0 ? p.gramramada+'g/m²' : '';
const rend  = p.rendimento || '';
const pmed  = Number(p.pesopadrao)>0 ? Math.round(Number(p.pesopadrao))+'KG' : '';
const barca = fich.barca_override ? String(fich.barca_override) : ((Number(p.pesopadrao)>0 && Number(p.qtdemultipla)>0) ? Math.round(Number(p.pesopadrao)*Number(p.qtdemultipla))+'KG' : '');
// linha de pesos: só imprime o que existe (ex.: produto comprado não tem barca de tingimento)
const pesos = [pmed ? 'PESO MÉDIO DA PEÇA '+pmed : '', barca ? 'PESO DA BARCA DE TINGIMENTO '+barca : ''].filter(function(x){return x;}).join(' - ');
// SOBRE A MALHA = cadastro (sobre_texto) com fallback para observacoesgerais do ERP
const sobre = fich.sobre_texto || p.observacoesgerais || '';
const carac = p.caracteristica_texto || fich.caracteristica_texto || '';
const heroUrl = BASE + encodeURIComponent(fich.hero_asset || ('hero_' + cod + '.jpg'));
// título: nome comprido é estreitado (scaleX) para caber antes do painel; nomes curtos ficam idênticos ao modelo
function titleEm(s){ var w=0; for(var i=0;i<s.length;i++){ var ch=s.charAt(i); w += (' .IÍ'.indexOf(ch)>-1)?0.24 : ('MW'.indexOf(ch)>-1)?0.75 : ('EFLTZÉÊ1-+/'.indexOf(ch)>-1)?0.41 : 0.5; } return w; }
var tEm = titleEm(nome); var tScale = tEm>8.9 ? (0.64*8.9/tEm) : 0.64;

// SUGESTÕES DE USO = cadastro (sugestoes_json) com fallback para descricaoalternativa separada por "-"
var sugest = [];
try { sugest = fich.sugestoes_json ? JSON.parse(fich.sugestoes_json) : []; } catch(e){ sugest = []; }
if (!sugest.length) { sugest = String(p.descricaoalternativa||'').split('-').map(function(s){return s.trim();}).filter(function(s){return s.length;}); }

// BENEFÍCIOS = cadastro (beneficios_json) com fallback para descricaocompacta1 do ERP (split por "-")
var benef = [];
try { benef = fich.beneficios_json ? JSON.parse(fich.beneficios_json) : []; } catch(e){ benef = []; }
if (!benef.length) { benef = String(p.descricaocompacta1||'').split('-').map(function(s){return s.trim();}).filter(function(s){return s.length;}); }

// ---- cartela (cores) = ERP. Regra (SQL do nó "Nekt Cartela Query"):
//      cor do produto ATIVA + Coleção = 1 (Coleção Atual) + (figura OU RGB) no Cadastro de Cores.
//      O que aparece é a FIGURA cadastrada na cor (aba Imagem do Cadastro de Cores), que já traz código e nome.
//      Sem figura sincronizada, a cor é desenhada pelo RGB. Sem figura e sem RGB, não aparece.
//      Ordem = sequencia do ERP; a ficha mostra as 14 primeiras.
function rgbHex(r,g,b){ function h(n){ n=Math.max(0,Math.min(255,Math.round(Number(n)||0))); return ('0'+n.toString(16)).slice(-2); } return '#'+h(r)+h(g)+h(b); }
function nearWhite(hex){ var n=parseInt(hex.slice(1),16); return ((n>>16)&255)>=230&&((n>>8)&255)>=230&&(n&255)>=230; }
function rgbOk(c){ var r=Number(c.corrgb_r), g=Number(c.corrgb_g), b=Number(c.corrgb_b); return r>=0&&g>=0&&b>=0 && (r+g+b>0 || /preto|black/i.test(c.nome||'')); }
// figuras: tabela ft_cor_imagens (cópia das figuras do ERP feita pelo "Sync Figuras"), indexadas pelo código da imagem
var figs={}; try{ $('Get Cor Img').all().forEach(function(it){ var j=it.json||{}; if(j.codimagem && j.b64) figs[String(j.codimagem)]=j; }); }catch(e){ figs={}; }
var erpCores=[]; try{ erpCores = ($('Parse Cartela').first().json.cartela)||[]; }catch(e){ erpCores=[]; }
var vistos={};
erpCores = erpCores.filter(function(c){ var k=String(c.codgrade); if(vistos[k]) return false; vistos[k]=1; return true; });
erpCores.sort(function(a,b){ return (Number(a.sequencia)||0)-(Number(b.sequencia)||0); });
var cores = [];
erpCores.forEach(function(c){
  var f = figs[String(c.codimagem||'')], ok = rgbOk(c);
  if (!f && !ok) return;
  var hex = ok ? rgbHex(c.corrgb_r,c.corrgb_g,c.corrgb_b) : '';
  cores.push({cod:c.codgrade, nome:c.nome||'', hex:hex, borda:hex?nearWhite(hex):false, fig:f?('data:'+(f.mime||'image/jpeg')+';base64,'+f.b64):''});
});

// ---- ícones do meio: do cadastro (icones_json) com fallback para os 5 padrão ----
const ICON_LABELS = {easycare:'Easy Care',elasticidade:'Elasticidade',shape:'Shape',toquemacio:'Toque Macio',conforto:'Conforto'};
var icItems=[]; try{ icItems = fich.icones_json ? JSON.parse(fich.icones_json) : []; }catch(e){ icItems=[]; }
var icones;
if (icItems.length){
  icones = icItems.map(function(it){ if(typeof it==='string'){ return {id:it, label:ICON_LABELS[it]||it}; } return {id:it.id, label:it.label||ICON_LABELS[it.id]||it.id}; });
} else {
  icones = [{id:'easycare',label:'Easy Care'},{id:'elasticidade',label:'Elasticidade'},{id:'shape',label:'Shape'},{id:'toquemacio',label:'Toque Macio'},{id:'conforto',label:'Conforto'}];
}

// ---- cartela: posições exatas do mapa (14 amostras) ----
const SW_X = [36.30,73.96,111.73,149.39,187.06,224.73,262.39,300.06,338.58,374.84,412.04,449.25,486.46,523.67];
const LG_X = [54.52,91.64,128.75,165.86,202.96,240.07,277.18,314.30,353.49,391.37,428.45,465.55,502.63,539.73];
let swHtml='';
for (let i=0;i<cores.length && i<14;i++){
  const c=cores[i]; const x=SW_X[i]!=null?SW_X[i]:(36.30+i*37.5); const lx=LG_X[i]!=null?LG_X[i]:x+14;
  const top = (i===8)?638.59:638.33;
  if (c.fig){ // figura do ERP (188x248px): o quadrado dela (124px, a 32px da esquerda e 17px do topo) cai exatamente sobre a amostra do modelo
    swHtml += '<img class="chip" src="'+c.fig+'" style="left:'+(x-7.63).toFixed(2)+'pt;top:'+(top-4.05).toFixed(2)+'pt">';
    continue;
  }
  var style = 'background:'+c.hex+';'+(c.borda?'border:1.5pt solid #000;':'');   // cor clara ganha contorno
  swHtml += '<div class="sw" style="left:'+x+'pt;top:'+top+'pt;'+style+'"></div>';
  const nm = esc(c.nome).replace(/ /g,'<br>'); // nomes de 2 palavras quebram
  swHtml += '<div class="abs ctr" style="left:'+lx+'pt;top:672.2pt;width:40pt"><div class="t-colcode">'+esc(c.cod)+'</div><div class="t-colname">'+nm+'</div></div>';
}

// ---- sugestões (lista no painel) ----
let sugHtml='';
for (let i=0;i<sugest.length;i++){ sugHtml += '<div><span class="bul"></span>'+esc(sugest[i])+'</div>'; }

// ---- benefícios (4 bullets sob SOBRE A MALHA; baselines mapa: 552,38 / 566,64 / 580,90 / 595,15) ----
let benHtml='';
if (benef.length){
  benHtml = '<div class="abs t-body list" style="left:42.25pt;top:545.84pt;width:320pt;max-height:71.3pt;overflow:hidden">';
  for (let i=0;i<benef.length;i++){ benHtml += '<div><span class="bul"></span>'+esc(benef[i])+'</div>'; }
  benHtml += '</div>';
}

// ---- ícones do meio (faixa Z7): default 5 = posições exatas do mapa; custom = centralizado ----
var isDef5 = icones.length===5 && icones[0].id==='easycare' && icones[1].id==='elasticidade' && icones[2].id==='shape' && icones[3].id==='toquemacio' && icones[4].id==='conforto';
let icHtml='', icDiv='';
if (isDef5){
  const IC_X=[164.53,217.89,270.51,319.25,372.58], IC_Y=[717.43,720.05,719.37,721.10,717.98], IC_W=[56.27,55.52,56.27,55.52,62.27], IC_H=[57.02,55.52,56.27,55.52,62.27];
  const LEG_CX=[192.79,245.74,298.65,349.01,403.54], LEG_TOP=[763.73,762.98,765.82,766.82,766.83];
  const DIV_X=[218.86,276.58,319.73,377.35];
  for (let i=0;i<5;i++){
    icHtml += '<img class="abs" src="'+BASE+'icon_'+icones[i].id+'.png" style="left:'+IC_X[i]+'pt;top:'+IC_Y[i]+'pt;width:'+IC_W[i]+'pt;height:'+IC_H[i]+'pt">';
    icHtml += '<div class="abs t-iconleg ctr" style="left:'+LEG_CX[i]+'pt;top:'+LEG_TOP[i]+'pt;width:72pt">'+esc(icones[i].label)+'</div>';
  }
  for (let i=0;i<DIV_X.length;i++){ icDiv += '<div class="vdiv" style="left:'+DIV_X[i]+'pt;top:733.16pt;height:35.36pt"></div>'; }
} else {
  var CX=297.75, SLOT=52.72, S=56, ICTOP=719, LEGTOP=764.5, N=icones.length;
  var c0 = CX - (N-1)*SLOT/2;
  for (let i=0;i<N;i++){
    var ctr = c0 + i*SLOT;
    icHtml += '<img class="abs" src="'+BASE+'icon_'+icones[i].id+'.png" style="left:'+(ctr-S/2)+'pt;top:'+ICTOP+'pt;width:'+S+'pt;height:'+S+'pt;object-fit:contain">';
    icHtml += '<div class="abs t-iconleg ctr" style="left:'+ctr+'pt;top:'+LEGTOP+'pt;width:72pt">'+esc(icones[i].label)+'</div>';
  }
  for (let i=0;i<N-1;i++){ var dx=c0+i*SLOT+SLOT/2; icDiv += '<div class="vdiv" style="left:'+dx+'pt;top:733.16pt;height:35.36pt"></div>'; }
}

const html =
'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
+'<link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400&display=swap" rel="stylesheet">'
+'<style>'
+"@font-face{font-family:'GS';src:url('"+BASE+"GillSansMT-Regular.ttf') format('truetype')}"
+"@font-face{font-family:'GSB';src:url('"+BASE+"GillSans-Bold.ttf') format('truetype')}"
+"@font-face{font-family:'GSL';src:url('"+BASE+"GillSans-Light.ttf') format('truetype')}"
+"@font-face{font-family:'Anton';src:url('"+BASE+"Anton.ttf') format('truetype')}"
+'@page{size:595.5pt 842.25pt;margin:0}*{margin:0;padding:0;box-sizing:border-box}'
+'html,body{width:595.5pt;height:842.25pt}.page{position:relative;width:595.5pt;height:842.25pt;background:#fff;overflow:hidden;color:#000}'
+'.abs{position:absolute}.ctr{text-align:center;transform:translateX(-50%)}'
+'.t-art{font-family:GSL;font-size:13.06pt;line-height:1;white-space:nowrap}'
+'.t-title{font-family:Anton;font-weight:400;font-size:58.8pt;line-height:1;white-space:nowrap;transform:scaleX(0.64);transform-origin:left top}'
+'.t-label{font-family:GSB;font-size:9.59pt;line-height:1;white-space:nowrap}'
+'.t-panel{font-family:GSB;font-size:14pt;line-height:1;white-space:nowrap}'
+'.t-body{font-family:GS;font-size:9.59pt;line-height:14.26pt}'
+'.t-val{font-family:GS;font-size:9.59pt;line-height:1;white-space:nowrap}'
+'.t-colcode,.t-colname{font-family:"Open Sans";font-size:7.59pt;line-height:7.9pt;text-align:center}'
+'.t-iconleg{font-family:GS;font-size:8.61pt;line-height:1;text-align:center;white-space:nowrap}'
+'.t-foot{font-family:GS;font-size:8pt;line-height:9pt}'
+'.hero-clip{left:0;top:0;width:595.5pt;height:280.61pt;overflow:hidden}.hero-clip img{position:absolute;left:-34.15pt;top:-307.15pt;width:673pt;height:898.09pt;object-fit:cover}'
+'.panel{left:382.36pt;top:309.25pt;width:178.65pt;height:270.76pt;background:#ECECEC}'
+'.vdiv{position:absolute;width:.75pt;background:#000}'
+'.list div{position:relative;padding-left:8.8pt}.bul{position:absolute;left:0;top:50%;width:2.25pt;height:2.25pt;border-radius:50%;background:#000;transform:translateY(-50%)}'
+'.sw{position:absolute;width:29.57pt;height:31.19pt;border-radius:7.5pt}'
+'.chip{position:absolute;width:44.83pt;height:59.14pt;mix-blend-mode:multiply}'
+'.foot-band{left:0;top:800.83pt;width:595.48pt;height:41.38pt;background:#CFB58A}'
+'.folha-clip{left:95.35pt;top:812.28pt;width:20.26pt;height:19.51pt;overflow:hidden}.folha-clip img{position:absolute;left:-12.59pt;top:-13.75pt;width:45.77pt;height:45.77pt}'
+'</style></head><body><div class="page">'
+'<div class="abs hero-clip"><img src="'+heroUrl+'"></div>'
+'<div class="abs t-art" style="left:36.21pt;top:301.1pt">ARTIGO: '+esc(cod)+'</div>'
+'<div class="abs t-title" style="left:34.75pt;top:313pt'+(tScale!==0.64?(';transform:scaleX('+tScale.toFixed(4)+')'):'')+'">'+esc(nome)+'</div>'
+'<div class="abs panel"></div>'
+'<img class="abs" src="'+BASE+'logo.png" style="left:415.05pt;top:320.53pt;width:113.29pt;height:27.01pt">'
+'<div class="abs t-panel ctr" style="left:471.68pt;top:367.43pt">COLEÇÃO</div>'
+'<div class="abs t-label" style="left:402.09pt;top:415.37pt">SUGESTÕES DE USO:</div>'
+'<div class="abs t-body list" style="left:409.59pt;top:427.7pt;width:145pt;max-height:142.6pt;overflow:hidden">'+sugHtml+'</div>'
+'<div class="abs t-label ctr" style="left:69.77pt;top:405.99pt">COMPOSIÇÃO</div><div class="abs t-val ctr" style="left:68.14pt;top:421.39pt">'+esc(comp)+'</div>'
+'<div class="vdiv" style="left:112.25pt;top:408.52pt;height:19.09pt"></div>'
+'<div class="abs t-label ctr" style="left:144.09pt;top:405.99pt">LARGURA</div><div class="abs t-val ctr" style="left:143.30pt;top:421.39pt">'+esc(larg)+'</div>'
+'<div class="vdiv" style="left:177.56pt;top:409.05pt;height:19.09pt"></div>'
+'<div class="abs t-label ctr" style="left:218.45pt;top:405.99pt">GRAMATURA</div><div class="abs t-val ctr" style="left:218.46pt;top:421.39pt">'+esc(gram)+'</div>'
+'<div class="vdiv" style="left:263.72pt;top:409.93pt;height:19.09pt"></div>'
+'<div class="abs t-label ctr" style="left:309.39pt;top:405.99pt">RENDIMENTO</div><div class="abs t-val ctr" style="left:306.39pt;top:421.39pt">'+esc(rend)+'</div>'
+'<div class="abs t-label" style="left:36.20pt;top:464.99pt">SOBRE A MALHA:</div>'
+'<div class="abs t-body" style="left:36.20pt;top:479.24pt;width:345pt;max-height:'+(benef.length?'57.04':'128.34')+'pt;overflow:hidden">'+esc(sobre).replace(/\n/g,'<br>')+'</div>'
+benHtml
+'<div class="abs t-label" style="left:33.46pt;top:623.28pt">CARTELA DE CORES:</div>'
+swHtml
+'<div class="abs t-val ctr" style="left:297.18pt;top:704.9pt">'+esc(pesos)+'</div>'
+icHtml+icDiv
+'<div class="abs foot-band"></div>'
+'<div class="abs folha-clip"><img src="'+BASE+'folha.png"></div>'
+'<div class="abs t-foot" style="left:117.80pt;top:815pt">Produto desenvolvido com<br>tecnologia e responsabilidade</div>'
+'<div class="vdiv" style="left:221.0pt;top:815.03pt;height:19.09pt"></div>'
+'<img class="abs" src="'+BASE+'rodape_instagram.png" style="left:227.25pt;top:816.25pt;width:15.5pt;height:15.5pt">'
+'<div class="abs t-foot" style="left:252pt;top:820.5pt">&#64;soultextil</div>'
+'<div class="vdiv" style="left:297.8pt;top:815.03pt;height:19.09pt"></div>'
+'<img class="abs" src="'+BASE+'rodape_globe.png" style="left:302pt;top:816pt;width:16pt;height:16pt">'
+'<div class="abs t-foot" style="left:328.7pt;top:820.5pt">www.soultextil.com.br</div>'
+'<div class="vdiv" style="left:409.4pt;top:813.90pt;height:19.09pt"></div>'
+'<img class="abs" src="'+BASE+'rodape_phone.png" style="left:414.75pt;top:816pt;width:14.5pt;height:16pt">'
+'<div class="abs t-foot" style="left:439.1pt;top:820.5pt">0800 278 0018</div>'
+'</div></body></html>';

return [{ json: { html: html } }];
