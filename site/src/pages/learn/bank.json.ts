// 题库与记忆卡（客户端按需拉取，浏览器可缓存；内容来自 data/learn/，构建前由 prepare-learn.mjs 生成）
import bank from '../../generated/learn-bank.json';
export const GET = () => new Response(JSON.stringify(bank), { headers: { 'content-type': 'application/json; charset=utf-8' } });
