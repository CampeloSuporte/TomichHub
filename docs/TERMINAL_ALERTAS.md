# Terminal SSH — alertas de "copiado" e de conexão perdida

Desde 08/12/2026 o Terminal (`/clientes/terminal/`) mostra alertas no topo da tela, bem visíveis
(antes era só um aviso pequeno no canto).

## Copiado para a área de transferência

- Selecionar texto e clicar com o **botão direito** copia e mostra o alerta 📋 **"Copiado para a
  área de transferência"**, com o começo do texto, o nº de caracteres e de linhas.
- Também aparece ao copiar pela seleção com o botão esquerdo (preferência "Copiar ao selecionar").
- Some sozinho em ~2 s; copiar de novo troca o alerta (não empilha).
- Botão direito sem seleção continua colando (com a confirmação de várias linhas).

## Conexão perdida com o host

Alerta vermelho 🔌 **"Conexão perdida com o host"** com o nome/IP do host, que **fica até fechar**,
e a aba do terminal ganha uma faixa vermelha. Botões: **↻ Reconectar** e **Ir para a aba**.

Dispara quando:

- o servidor avisa que a sessão com o equipamento caiu (`type: error` + `sessao_encerrada`);
- o WebSocket cai com a sessão no ar (rede, Daphne reiniciando). O texto diz se vai tentar
  reconectar sozinho.

Não dispara ao fechar a aba nem ao clicar em Reconectar (o socket velho é trocado antes).
Quando a sessão volta (`connected`), o alerta some, a faixa sai e aparece "✓ Reconectado".
Com a página em segundo plano, também sai notificação do sistema — só se o navegador já tiver
permissão de notificações para o CRM (o terminal não pede permissão).

## Onde está

`clientes/templates/terminal.html`: `alertaTerminal`, `fecharAlertaTerminal`,
`alertarConexaoPerdida`, `limparAlertaConexao`, `copiarSelecao`, e os handlers `onmessage`/`onclose`
de `conectarWebSocket`. Teste no Chrome: `clientes/tests_terminal_alertas_navegador.py`.
