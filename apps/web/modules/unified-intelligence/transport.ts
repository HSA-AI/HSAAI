import { type Transport, type Json, PilotError, pathAllowed } from './contract';
export const webTransport:Transport=async(path,method,body,signal)=>{
  if(!pathAllowed(path,method))throw new PilotError(422);
  const r=await fetch(`/api/unified-intelligence/${path}`,{method,signal,credentials:'same-origin',cache:'no-store',redirect:'error',headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},body:body===undefined?undefined:JSON.stringify(body)});
  if(!r.ok)throw new PilotError(r.status);
  if(!r.headers.get('content-type')?.includes('application/json'))throw new PilotError(502);
  return await r.json() as Json;
};
