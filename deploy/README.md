# SaveForge no k8s (Proxmox) com túnel do Cloudflare

O editor roda num pod com `hostNetwork`, na mesma rede de casa do PS5, e fica acessível pela internet em
`https://saveforge-app.slashicorp.com.br` através de um túnel do Cloudflare. Cada push na `main` gera a imagem no
GHCR e faz o deploy pelo runner que mora no cluster.

```
push na main ──► GitHub Actions (build) ──► ghcr.io/dihogoteixeira/saveforge:<sha>
                         │
                         └─► runner no cluster (namespace saveforge) ──► kubectl apply -k deploy/k8s/app

internet ──► Cloudflare ──► cloudflared (pod) ──► Service saveforge:7283 ──► pod (hostNetwork) ◄── PS5 (TCP 1004-1005, UDP 1006)
```

## O que fica onde

| Pasta | Quem aplica | O que tem |
| --- | --- | --- |
| `deploy/k8s/app` | a pipeline, a cada deploy | o editor, o PVC de dados, o Service, o cloudflared, o ConfigMap |
| `deploy/k8s/bootstrap` | você, uma vez só | o namespace, o runner, a service account e as permissões dele |

Os segredos nunca vão para o repositório: são criados à mão no cluster.

## Instalação (uma vez só)

### 1. Namespace e runner

```bash
kubectl apply -k deploy/k8s/bootstrap
```

### 2. Token de registro do runner

Gere um token de registro (vale 1 hora) e crie o segredo. O runner se registra sozinho e guarda o registro no PVC.

```bash
gh api -X POST repos/dihogoteixeira/saveforge/actions/runners/registration-token --jq .token | tr -d '\n' \
  | kubectl -n saveforge create secret generic saveforge-runner-registration --from-file=token=/dev/stdin
kubectl -n saveforge rollout restart deployment/saveforge-runner
```

### 3. Senha do editor (token)

Quem não tiver esse token recebe 403. Guarde-o num gerenciador de senhas.

```bash
kubectl -n saveforge create secret generic saveforge \
  --from-literal=token="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
```

Para ver o token depois:

```bash
kubectl -n saveforge get secret saveforge -o jsonpath='{.data.token}' | base64 -d
```

### 4. Túnel do Cloudflare

Tudo no plano gratuito do Cloudflare. O script cria o túnel `saveforge`, liga `saveforge-app.slashicorp.com.br` ao
Service do editor, cria os registros DNS (o editor pelo túnel e o site no GitHub Pages) e grava o token do túnel no
cluster. Ele não mostra nenhum segredo e pode ser rodado de novo.

```bash
CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=... deploy/cloudflare-tunnel.sh
```

O token da API precisa de **Account → Cloudflare Tunnel: Edit** e **Zone → DNS: Edit**. O hostname do editor tem um
nível só (`saveforge-app.`), coberto pelo certificado gratuito (Universal SSL).

### 5. Imagem pública no GHCR

Depois do primeiro build, em **GitHub → seu perfil → Packages → saveforge → Package settings**, mude a visibilidade
para **Public**. O código já é público e a imagem não tem nenhum modelo 3D, então o cluster consegue baixá-la sem
credenciais.

### 6. Primeiro acesso

Abra `https://saveforge-app.slashicorp.com.br` (ou `http://<IP do nó>:7283` na rede de casa). Aparece a tela
**Entrar no SaveForge**: digite o token uma vez e o navegador fica com um cookie de sessão. Um token errado espera um
segundo antes de responder, para atrasar tentativas.

## Rede e portas

- O pod usa a rede do nó (`hostNetwork`), porque o PS5 procura o editor por broadcast UDP na porta 1006 e se conecta
  em TCP 1004 e 1005. Se o nó tiver firewall, libere essas portas para a rede de casa.
- `allow` no ConfigMap diz quem pode abrir o editor: o próprio nó, a rede de casa (`192.168.15.0/24`) e os pods do
  cluster (`10.244.0.0/16`, de onde vem o cloudflared). Todos ainda precisam do token.
- Algumas ações só funcionam abrindo o editor no próprio nó (`127.0.0.1`), por segurança: sair da conta do
  GarlicSaves, abrir backups antigos e importar arquivos locais.

## Modelos 3D

A imagem não traz nenhum modelo. Cada modelo é baixado do savegarage.dev na primeira vez que você o abre e fica
guardado no PVC `saveforge-data` (`/app/data/assets3d-cache`). Ele sobrevive a reinícios e a novos deploys, e nada
disso vai para o repositório ou para a imagem.
