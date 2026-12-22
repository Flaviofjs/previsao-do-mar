// Teste do ponto 2 (index.html): veredito nunca "Bom para sair" com aviso vigente ou boletim sem confirmação.
// Roda com: node scripts/test_veredito_boletim.js index.html  (sem navegador; extrai as duas funções do HTML)
const fs = require('fs'), assert = require('assert');
const html = fs.readFileSync(process.argv[2], 'utf8');
const pega = nome => { const i = html.indexOf('function ' + nome + '(');
  assert(i >= 0, 'faltou ' + nome); const m = /\r?\n\}\r?\n/.exec(html.slice(i));
  assert(m, 'fim de ' + nome); return html.slice(i, i + m.index + m[0].length); };
const { estadoBoletim, vereditoComBoletim } = new Function(
  pega('estadoBoletim') + pega('vereditoComBoletim') + 'return {estadoBoletim, vereditoComBoletim};')();

const AGORA = Date.parse('2026-12-21T12:00:00Z'), CONF = '2026-12-21T11:30:00Z';
const v2 = (areas, status = 'ok') => ({ versao: 2, status, conferido_em_utc: CONF, areas });
const ver = (b, dia = '2026-12-21', base = 0) => vereditoComBoletim(base, estadoBoletim(b, 'Sul Oceânica', AGORA), dia);
let n = 0; const t = (nome, f) => { f(); n++; console.log('ok - ' + nome); };

t('aviso vigente na área derruba o verde', () => {
  const r = ver(v2({ 'SUL OCEÂNICA': { status: 'aviso', avisos: [{ texto: 'A', valido_ate_utc: '2026-12-22T00:00:00+00:00' }] } }));
  assert.strictEqual(r.verdict, 1); assert(r.motivo);
});
t('aviso sem validade legível também derruba o verde', () => {
  assert.strictEqual(ver(v2({ 'SUL OCEÂNICA': { status: 'aviso', avisos: [{ texto: 'A', valido_ate_utc: null }] } })).verdict, 1);
});
t('área nao_sei derruba o verde', () => {
  assert.strictEqual(ver(v2({ 'SUL OCEÂNICA': { status: 'nao_sei', avisos: [] } })).verdict, 1);
});
t('boletim geral nao_sei derruba o verde', () => {
  assert.strictEqual(ver(v2({ 'SUL OCEÂNICA': { status: 'sem_aviso', avisos: [] } }, 'nao_sei')).verdict, 1);
});
t('boletim ausente ou atrasado derruba o verde', () => {
  assert.strictEqual(ver(null).verdict, 1);
  assert.strictEqual(ver({ ...v2({ 'SUL OCEÂNICA': { status: 'sem_aviso', avisos: [] } }), conferido_em_utc: '2026-12-21T08:00:00Z' }).verdict, 1);
});
t('sem aviso confirmado mantém o verde', () => {
  const r = ver(v2({ 'SUL OCEÂNICA': { status: 'sem_aviso', avisos: [] } }));
  assert.strictEqual(r.verdict, 0); assert.strictEqual(r.motivo, null);
});
t('só aviso vencido mantém o verde', () => {
  assert.strictEqual(ver(v2({ 'SUL OCEÂNICA': { status: 'aviso', avisos: [{ texto: 'A', valido_ate_utc: '2026-12-21T06:00:00+00:00' }] } })).verdict, 0);
});
t('aviso que vence antes do dia escolhido não derruba aquele dia', () => {
  const b = v2({ 'SUL OCEÂNICA': { status: 'aviso', avisos: [{ texto: 'A', valido_ate_utc: '2026-12-22T00:00:00+00:00' }] } });
  assert.strictEqual(ver(b, '2026-12-23').verdict, 0);
});
t('nunca melhora veredito que já era ruim', () => {
  assert.strictEqual(ver(null, '2026-12-21', 2).verdict, 2);
});
t('formato antigo com aviso listado derruba o verde', () => {
  assert.strictEqual(ver({ conferido_em_utc: CONF, avisos_por_area: { 'SUL OCEÂNICA': ['A'] } }).verdict, 1);
});
console.log(n + ' testes OK');
