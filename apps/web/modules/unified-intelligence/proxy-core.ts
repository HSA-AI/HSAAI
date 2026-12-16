import { BASE, pathAllowed } from './contract';
const headers={'Cache-Control':'no-store, private','Content-Type':'application/json','X-Content-Type-Options':'nosniff'};
function fail(status:number){return Response.json({detail:'Unified intelligence request unavailable'},{status,headers});}
async function readBounded(stream:ReadableStream<Uint8Array>|null,max:number):Promise<string>{
  if(!stream)return '';const reader=stream.getReader();let size=0;const decoder=new TextDecoder('utf-8',{fatal:true});let result='';
  try{while(true){const {done,value}=await reader.read();if(done)break;size+=value.byteLength;if(size>max){await reader.cancel();throw new Error('size');}result+=decoder.decode(value,{stream:true});}return result+decoder.decode();}finally{reader.releaseLock();}
}
export async function pilotProxy(request:Request,segments:string[],token:string|undefined,config:{publicUrl:string;gatewayUrl:string},fetcher:typeof fetch=fetch){
  const path=segments.join('/'),method=request.method;
  if(segments.some(s=>s.includes('/'))||!pathAllowed(path,method)||new URL(request.url).search)return fail(404);
  // The backend verifies the original bearer, RBAC, scope and OPA independently.
  // Ignore all browser-supplied identity and Authorization headers.
  if(request.headers.get('x-requested-with')!=='XMLHttpRequest')return fail(403);
  if(['cross-site','same-site'].includes(request.headers.get('sec-fetch-site')||''))return fail(403);
  if(method==='POST'){
    let origin:string;try{origin=new URL(config.publicUrl||new URL(request.url).origin).origin;}catch{return fail(503);}
    if(request.headers.get('origin')!==origin||!request.headers.get('content-type')?.startsWith('application/json'))return fail(403);
  }
  if(!token||token.length>16384||!/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token))return fail(401);
  let body:string|undefined;
  if(method==='POST')try{const parsed=JSON.parse(await readBounded(request.body,32768));if(!parsed||typeof parsed!=='object'||Array.isArray(parsed))return fail(422);body=JSON.stringify(parsed);}catch{return fail(422);}
  try{
    const gateway=new URL(config.gatewayUrl);
    if(!['http:','https:'].includes(gateway.protocol)||gateway.username||gateway.password||gateway.pathname!=='/'||gateway.search||gateway.hash)return fail(503);
    const response=await fetcher(new URL(BASE+path,gateway),{method,body,cache:'no-store',redirect:'error',signal:AbortSignal.timeout(185000),headers:{Authorization:`Bearer ${token}`,'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'}});
    if(!response.ok){await response.body?.cancel();return fail([400,401,403,404,409,422,429,502,503,504].includes(response.status)?response.status:502);}
    if(!response.headers.get('content-type')?.includes('application/json'))return fail(502);
    const data=JSON.parse(await readBounded(response.body,524288));
    return Response.json(data,{status:response.status,headers});
  }catch{return fail(502);}
}
