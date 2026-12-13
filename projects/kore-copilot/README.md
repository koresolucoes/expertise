# Kore Copilot — MVP 0.1

Assistente nativo GNOME para a Kore AI Workstation. Acompanhamento: [issue #22](https://github.com/koresolucoes/expertise/issues/22).

## O que está implementado

- Interface GTK4/Libadwaita, seleção de projeto e diagnóstico local de Fedora, GNOME, CPU, RAM, disco, ZRAM e boot.
- Consulta Git status sem locks opcionais e sem fsmonitor.
- Lançamento do Codex em Ptyxis, no projeto escolhido, com sandbox read-only e aprovação on-request. O processo de autenticação e as permissões continuam sendo administrados pelo próprio Codex; o aplicativo não integra nem controla as ferramentas MCP configuradas nele.
- Chat com Ollama local em 127.0.0.1:11434, histórico curto apenas em memória, sem proxy/redirect e sem execução automática de comandos. O diagnóstico e o Git status não são anexados ao chat automaticamente.
- Instalador com prévia, instalação no perfil de usuário e desinstalação dos arquivos gerenciados. Não altera extensões, serviços, pacotes nem dotfiles.

## Executar no Fedora

Instale dependências ausentes somente se necessário:

```bash
sudo dnf install python3-gobject gtk4 libadwaita git ptyxis
```

A partir deste repositório, na branch do MVP:

```bash
cd projects/kore-copilot
python3 -m unittest discover -v
/usr/bin/python3 app.py
```

Para instalar um atalho no menu:

```bash
python3 install.py --dry-run
python3 install.py --apply
```

Para ativar por tecla: Configurações do GNOME > Teclado > Atalhos personalizados. Crie um atalho para o comando `gtk-launch io.github.koresolucoes.Copilot` (por exemplo Super+Alt+K se livre). O MVP não altera dconf automaticamente.

O diagnóstico e Git funcionam sem IA. Para conversar, instale/valide Ollama separadamente, mantenha a API apenas no loopback, inicie o serviço sob demanda e baixe um modelo leve:

```bash
ollama pull qwen3:1.7b
```

O serviço precisa estar em execução antes do pull/chat. Se estiver instalado sem serviço ativo, use `ollama serve` em terminal separado. Não habilite dois servidores concorrentes. O modelo pode ser alterado na interface. A aplicação não inicia Ollama nem instala Codex; confirme que o Codex existente está autenticado e que `codex` está no PATH da sessão gráfica.

## Segurança e limites

- Sem sudo automático, sem acesso à produção, sem execução de comandos gerados pelo modelo. Diagnóstico e chat são separados.
- Codex é um agente externo: o sandbox de leitura limita comandos locais, não substitui revisão de aprovações, configurações, ferramentas MCP ou conexões do próprio Codex. O provedor remoto pode receber contexto do projeto conforme sua configuração. Não selecione pastas com segredos sem revisar essas permissões.
- A interface gráfica, versão do Codex, reconhecimento do launcher e benchmark de Ollama precisam ser validados no Fedora do usuário. Não afirmamos que o desktop foi instalado.
- Sem voz, persistência, GNOME Shell extension, MCP de infraestrutura, painel de limites ou controle de desktop nesta versão. Esses componentes são backlog.

## Reversão

```bash
python3 install.py --uninstall
```

Remova manualmente apenas o atalho de teclado que você criou, se desejar. Pacotes instalados separadamente, Ollama, modelos e autenticação do Codex são preservados.

## Critérios de teste no Dell

1. Rodar testes unitários e abrir app sem instalar.
2. Executar diagnóstico e confirmar leitura de RAM/disco/boot; não compartilhar saídas com dados privados.
3. Selecionar projeto local, verificar Git e abrir Codex; checar sandbox/approval no terminal.
4. Testar uma pergunta em português no Ollama e medir RAM/latência; fechar serviço quando não usado.
5. Instalar, abrir pelo menu/atalho e desinstalar. Validar novamente GNOME e sistema.
