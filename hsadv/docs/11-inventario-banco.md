# 11 · Inventário do banco do cliente e separação da ATOM

> Levantamento de 11/12/2026, pelo workflow `ATOM · Banco · Scripts` (n8n Cloud), com a consulta fixa `hsadv/db/atom_rec/inventario.sql`. A consulta lê só o catálogo: nomes, contagens e tamanhos. Nenhum dado de pessoa. As evidências brutas estão em `hsadv/db/atom_rec/evidencias/`.

## O banco

- Postgres 17.6 no Supabase. A conexão de dono é o usuário `postgres`, que não é superusuário.
- Um único banco, com três sistemas do Dr. Fábio e os esquemas do Supabase.

| Esquema | Tabelas | Visões | Funções | Linhas (estimadas) | Tamanho | Uso |
|---|---|---|---|---|---|---|
| `raw` | 1 | 0 | 1 | 368 mil | 554 MB | Espelho do AutoJur (`raw.registro`, com RLS e 1 gatilho) |
| `sync` | 9 | 2 | 4 | 5,5 mil | 3,4 MB | Fila, limites, execuções, marcas e menus da sincronização |
| `esp` | 0 | 6 | 3 | — | — | Visões do espelho (pasta, pessoa, tarefa, informação...) |
| `briefing` | 3 | 1 | 0 | 1,7 mil | 3,9 MB | Notícias e posts |
| `recepcao` | 12 | 6 | 10 | 43 | 0,8 MB | Agente de recepção (migrações 0001 a 0012 aplicadas) |
| `public` | 0 | 0 | 0 | — | — | Vazio |
| `auth`, `storage`, `realtime`, `vault`, `extensions`, `graphql`... | — | — | — | — | — | Supabase |

Pontos que poderiam afetar um esquema novo. Nenhum afeta:
- **Gatilhos de evento:** só os do Supabase. `pgrst_ddl_watch` e `pgrst_drop_watch` recarregam o cache da API. Os `issue_pg_*` reagem só a `CREATE EXTENSION`, que a ATOM não usa.
- **Realtime:** a publicação `supabase_realtime` não é "para todas as tabelas" e tem 0 tabelas.
- **Privilégios padrão:** só valem para `public`, `storage`, `auth`, `graphql` e `realtime`. Nenhum vale para o banco todo, então nada é liberado sozinho no `atom_rec`.
- **pg_cron:** o processo existe, mas não há tabela `cron.job` neste banco.
- **API do Supabase:** o `authenticator` não tem configuração própria de esquemas expostos. Mesmo que o `atom_rec` fosse exposto, `anon`, `authenticated` e `service_role` não têm nenhum acesso a ele.

## O que a ATOM criou

Tudo fica no esquema **`atom_rec`**, com o registro em `atom_rec.migracao`.

| Migração | Aplicada | Conteúdo |
|---|---|---|
| 0001 · Base | 11/12/2026 | `config`, `numero_liberado`, `contato`, `envio`, `evento`, `sessao_canal`; função `contato_id()`; papel `atom_rec_escrita` |
| 0002 · Memória | 11/12/2026 | `memoria_sessao`; função `ficha_contato()` |
| 0003 · Despacho | 11/12/2026 | `despacho`; função `despacho_pegar()` |
| 0004 · Nascimento | **não aplicada** | Aguarda o aviso ao Dr. Fábio: é a única que mexe num objeto dele (`recepcao.v_pessoa_interna`) |

## Prova de que nada dele mudou

A impressão digital (`impressao_digital.sql`) tira o md5 da definição de cada objeto de todos os esquemas fora de `atom_rec`: colunas, visões, funções, restrições, índices, gatilhos, privilégios e papéis. Ela foi tirada antes e depois das migrações 0001 a 0003.

- `raw`, `sync`, `esp`, `briefing`, `recepcao`, `public` e todos os esquemas do Supabase: **idênticos**.
- Papéis, com 3 diferenças esperadas:
  - `atom_rec_escrita` é o papel novo;
  - `recepcao_agente` passou a pertencer a ele;
  - `postgres` também passou a pertencer a ele, porque desde a versão 16 o Postgres dá ao criador de um papel a posse dele.
- Execuções dos workflows existentes no Cloud: nas 24 horas antes, 32 execuções e 0 erros. A comparação das 24 horas depois fica para o relatório de auditoria seguinte.

## Ensaio antes do banco real

Num Postgres 16 descartável, foram aplicadas as 12 migrações do Dr. Fábio e depois as 4 da ATOM. Resultados:
- **Idempotência:** as 4 aplicadas duas vezes, sem erro e sem duplicar nada.
- **Impressão digital:** idêntica fora das exceções declaradas.
- **Desfazer:** recusa a ordem perigosa (apagar o esquema com a visão dele ainda dependente) e desfaz tudo na ordem certa.
- **Data de nascimento:** com a 0004, a tabela complementar faz a verificação responder `confere` / `nao_confere`. Se o espelho trouxer a data, a do espelho prevalece.
- **Permissões do `recepcao_agente`:**
  - grava em `atom_rec` e não apaga;
  - não cria objetos;
  - não lê a tabela de nascimentos nem a `v_pessoa_interna`.
- **`anon` e `service_role`:** sem acesso ao esquema.
- **Despacho:** não aceita duplicado, e a trava impede que duas execuções peguem o mesmo registro.
- **Trava curta:** com uma trava segurada por outro processo, a migração desistiu em 5 s, sem deixar nada pela metade.

## Como desfazer

Os arquivos `NNNN_desfazer.sql` ficam prontos e só rodam com ordem do Lucas. A ordem é 0004, 0003, 0002 e 0001. A 0001 apaga o esquema `atom_rec` e o papel, mas antes se recusa a rodar se ainda houver visão de outro esquema usando o `atom_rec`.
