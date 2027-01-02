-- Base du site « Fiche Appartement » (à exécuter une fois dans Supabase).
-- Les tables sont dans un schéma non exposé : le site ne peut passer que par les fonctions
-- publiques ci-dessous, qui exigent toutes une connexion valide.
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
create schema if not exists prive;
revoke all on schema prive from public;

create table if not exists prive.membres (
  id bigint generated always as identity primary key,
  nom text not null unique,
  mdp text not null,
  actif boolean not null default true
);
create table if not exists prive.sessions (
  jeton text primary key,
  membre_id bigint not null references prive.membres on delete cascade,
  expire timestamptz not null
);
create table if not exists prive.essais (ip text not null, quand timestamptz not null default now());
create index if not exists essais_quand on prive.essais (quand);
create table if not exists prive.residences (
  id bigint generated always as identity primary key,
  nom text not null check (length(nom) between 1 and 100),
  ville text not null check (length(ville) between 1 and 100),
  cree_le timestamptz not null default now()
);
create unique index if not exists residences_unique on prive.residences (lower(nom), lower(ville));
create table if not exists prive.appartements (
  id bigint generated always as identity primary key,
  residence_id bigint not null references prive.residences,
  batiment text not null check (length(batiment) <= 20),
  numero text not null check (length(numero) between 1 and 20),
  statut text check (statut in ('interesse','pas_interesse','rdv','absent')),
  maj_le timestamptz not null default now()
);
create unique index if not exists appartements_unique on prive.appartements (residence_id, lower(batiment), lower(numero));

alter table prive.membres enable row level security;
alter table prive.sessions enable row level security;
alter table prive.essais enable row level security;
alter table prive.residences enable row level security;
alter table prive.appartements enable row level security;

-- ---------- Gestion des accès (réservée au propriétaire, depuis Supabase) ----------
-- Ajouter quelqu'un ou changer son mot de passe : select prive.definir_membre('Prénom', 'mot de passe');
-- Couper un accès :                                 select prive.couper_membre('Prénom');
create or replace function prive.definir_membre(p_nom text, p_mdp text) returns text
language plpgsql set search_path = '' as $$
declare v_id bigint;
begin
  if length(p_mdp) < 4 then raise exception 'Mot de passe trop court : 4 caractères minimum'; end if;
  if exists (select 1 from prive.membres where nom <> p_nom and mdp = extensions.crypt(p_mdp, mdp)) then
    raise exception 'Ce mot de passe est déjà utilisé par quelqu''un d''autre';
  end if;
  insert into prive.membres (nom, mdp) values (p_nom, extensions.crypt(p_mdp, extensions.gen_salt('bf', 8)))
  on conflict (nom) do update set mdp = excluded.mdp, actif = true returning id into v_id;
  delete from prive.sessions where membre_id = v_id;
  return 'Accès enregistré pour ' || p_nom;
end $$;

create or replace function prive.couper_membre(p_nom text) returns text
language plpgsql set search_path = '' as $$
begin
  update prive.membres set actif = false where nom = p_nom;
  if not found then raise exception 'Personne à ce nom'; end if;
  delete from prive.sessions where membre_id = (select id from prive.membres where nom = p_nom);
  return 'Accès coupé pour ' || p_nom;
end $$;

-- ---------- Fonctions internes ----------
create or replace function prive.empreinte(t text) returns text
language sql immutable set search_path = '' as $$
  select pg_catalog.encode(pg_catalog.sha256(pg_catalog.convert_to(coalesce(t, ''), 'UTF8')), 'hex') $$;

create or replace function prive.exiger(p_jeton text) returns void
language plpgsql set search_path = '' as $$
begin
  if not exists (select 1 from prive.sessions s join prive.membres m on m.id = s.membre_id
                 where s.jeton = prive.empreinte(p_jeton) and s.expire > now() and m.actif) then
    raise exception 'SESSION';
  end if;
end $$;

-- ---------- Fonctions appelées par le site ----------
-- Renvoie une erreur au lieu de la lever : sinon l'essai raté ne serait pas enregistré.
create or replace function public.connexion(p_mdp text) returns json
language plpgsql security definer set search_path = '' as $$
declare v_ip text; v_h json; v_id bigint; v_jeton text;
begin
  v_h := nullif(current_setting('request.headers', true), '')::json;
  v_ip := coalesce(v_h->>'cf-connecting-ip', v_h->>'x-forwarded-for', '?');
  delete from prive.essais where quand < now() - interval '15 minutes';
  if (select count(*) from prive.essais where ip = v_ip) >= 10
     or (select count(*) from prive.essais) >= 100 then
    return json_build_object('erreur', 'TROP');
  end if;
  if length(coalesce(p_mdp, '')) between 4 and 72 then
    select id into v_id from prive.membres where actif and mdp = extensions.crypt(p_mdp, mdp) limit 1;
  end if;
  if v_id is null then
    insert into prive.essais (ip) values (v_ip);
    return json_build_object('erreur', 'MDP');
  end if;
  v_jeton := encode(extensions.gen_random_bytes(32), 'hex');
  delete from prive.sessions where expire < now();
  insert into prive.sessions values (prive.empreinte(v_jeton), v_id, now() + interval '90 days');
  return json_build_object('jeton', v_jeton);
end $$;

create or replace function public.deconnexion(p_jeton text) returns void
language sql security definer set search_path = '' as $$
  delete from prive.sessions where jeton = prive.empreinte(p_jeton) $$;

create or replace function public.lister_residences(p_jeton text) returns json
language plpgsql security definer set search_path = '' as $$
begin
  perform prive.exiger(p_jeton);
  return (select coalesce(json_agg(json_build_object('id', r.id, 'nom', r.nom, 'ville', r.ville,
            'nb', (select count(*) from prive.appartements a where a.residence_id = r.id))
            order by r.cree_le desc, r.id desc), '[]') from prive.residences r);
end $$;

create or replace function public.ajouter_residence(p_jeton text, p_nom text, p_ville text) returns json
language plpgsql security definer set search_path = '' as $$
declare v_id bigint;
begin
  perform prive.exiger(p_jeton);
  insert into prive.residences (nom, ville) values (btrim(p_nom), btrim(p_ville))
  on conflict do nothing returning id into v_id;
  if v_id is null then raise exception 'EXISTE'; end if;
  return json_build_object('id', v_id);
end $$;

-- Seule une résidence sans appartement peut être supprimée (faute de frappe, doublon).
create or replace function public.supprimer_residence(p_jeton text, p_id bigint) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform prive.exiger(p_jeton);
  if exists (select 1 from prive.appartements where residence_id = p_id) then raise exception 'NON_VIDE'; end if;
  delete from prive.residences where id = p_id;
end $$;

create or replace function public.lister_appartements(p_jeton text, p_residence bigint) returns json
language plpgsql security definer set search_path = '' as $$
begin
  perform prive.exiger(p_jeton);
  return (select coalesce(json_agg(json_build_object('id', id, 'batiment', batiment, 'numero', numero, 'statut', statut)), '[]')
          from prive.appartements where residence_id = p_residence);
end $$;

create or replace function public.ajouter_appartement(p_jeton text, p_residence bigint, p_batiment text, p_numero text) returns json
language plpgsql security definer set search_path = '' as $$
declare v_id bigint;
begin
  perform prive.exiger(p_jeton);
  insert into prive.appartements (residence_id, batiment, numero)
  values (p_residence, btrim(coalesce(p_batiment, '')), btrim(p_numero))
  on conflict do nothing returning id into v_id;
  if v_id is null then raise exception 'EXISTE'; end if;
  return json_build_object('id', v_id);
end $$;

create or replace function public.changer_statut(p_jeton text, p_id bigint, p_statut text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform prive.exiger(p_jeton);
  update prive.appartements set statut = p_statut, maj_le = now() where id = p_id;
  if not found then raise exception 'ABSENT'; end if;
end $$;

create or replace function public.supprimer_appartement(p_jeton text, p_id bigint) returns void
language plpgsql security definer set search_path = '' as $$
begin
  perform prive.exiger(p_jeton);
  delete from prive.appartements where id = p_id;
end $$;

revoke all on all functions in schema prive from public;
