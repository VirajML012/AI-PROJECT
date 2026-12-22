-- Replace TOKEN_DIGEST with the SHA-256 hex digest of the random server RPC token.
create schema if not exists student_voice;
revoke all on schema student_voice from public,anon,authenticated;
create table student_voice.records(id text primary key,v integer not null,done integer not null,payload text not null,stamp bigint not null);
create table student_voice.limits(bucket text primary key,n integer not null,expires bigint not null);
create table student_voice.meta(id text primary key,signature text not null);
alter table student_voice.records enable row level security;
alter table student_voice.limits enable row level security;
alter table student_voice.meta enable row level security;
revoke all on all tables in schema student_voice from public,anon,authenticated;
insert into student_voice.meta values ('rpc','TOKEN_DIGEST');
create function student_voice.process(op text, args jsonb) returns jsonb
language plpgsql security definer set search_path='' as $$
declare
 result jsonb;
 current_time_s bigint := floor(extract(epoch from now()));
 recid text := args->>'id';
 token text := current_setting('request.headers',true)::jsonb->>'x-survey-server';
begin
 if token is null or not exists(select 1 from student_voice.meta where id='rpc' and signature=encode(sha256(convert_to(token,'UTF8')),'hex')) then
   raise insufficient_privilege using message='Access denied';
 end if;
 case op
 when 'init' then
   insert into student_voice.meta values('key',args->>'signature') on conflict do nothing;
   select to_jsonb(signature=args->>'signature') into result from student_voice.meta where id='key';
 when 'get' then
   select jsonb_build_array(id,v,done,payload,stamp) into result from student_voice.records where id=recid;
 when 'remove' then
   delete from student_voice.records where id=recid;
   result:= 'true';
 when 'save' then
   if (args->>'v')::int=0 then
    insert into student_voice.records values(recid,1,0,args->>'payload',(args->>'stamp')::bigint) on conflict do nothing;
   else
    update student_voice.records set v=v+1,done=(args->>'done')::int,payload=args->>'payload',stamp=(args->>'stamp')::bigint
    where id=recid and done=0 and v=(args->>'v')::int;
   end if;
   result:=to_jsonb(found);
 when 'delete_record' then
   delete from student_voice.records where id=recid and v=(args->>'v')::int
    and done=(args->>'done')::int and stamp=(args->>'stamp')::bigint;
   result:=to_jsonb(found);
 when 'page' then
   select jsonb_build_object('rows',coalesce(jsonb_agg(jsonb_build_array(id,v,done,payload,stamp) order by id),'[]'::jsonb),
     'drafts',(select count(*) from student_voice.records where done=0)) into result
   from (select * from student_voice.records where done=coalesce((args->>'done')::int,1) and id>args->>'after' order by id limit 25) r;
 when 'allow' then
   if random()<0.01 then delete from student_voice.limits where expires<current_time_s; end if;
   insert into student_voice.limits as lim values(args->>'bucket',1,(args->>'expires')::bigint)
   on conflict(bucket) do update set n=lim.n+1 where lim.n<(args->>'cap')::int;
   result:=to_jsonb(found);
 when 'usage' then
   select jsonb_build_array(n) into result from student_voice.limits where bucket=args->>'bucket';
 else raise exception 'Unknown operation';
 end case;
 return jsonb_build_object('result',result);
end;
$$;
revoke all on function student_voice.process(text,jsonb) from public,authenticated;
grant usage on schema student_voice to anon;
grant execute on function student_voice.process(text,jsonb) to anon;
create function public.survey_request(op text,args jsonb) returns jsonb language sql security invoker set search_path='' as $$
 select student_voice.process(op,args)
$$;
revoke all on function public.survey_request(text,jsonb) from public,authenticated;
grant execute on function public.survey_request(text,jsonb) to anon;
