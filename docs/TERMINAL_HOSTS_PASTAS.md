# Terminal SSH — hosts em pastas por função

Desde 08/12/2026 o menu lateral **Hosts SSH** do Terminal (`/clientes/terminal/`) agrupa os
hosts de cada cliente em **pastas**, uma por **função do equipamento** (`Acesso.funcao`,
cadastro em Função de Equipamento): BRAS, CGNAT, BORDA, OLT…

## Comportamento

- Hierarquia: **cliente → pasta (função) → hosts**. Cada pasta mostra 📁, o nome e a contagem.
- Pastas em ordem alfabética; hosts sem função ficam na pasta **"Sem função"**, sempre por último.
- Clique no cabeçalho abre/fecha a pasta. As pastas abertas ficam lembradas no navegador
  (`localStorage['crm_terminal_pastas_abertas']`, chave `cliente||função`). Por padrão vêm fechadas.
- Ao digitar no **Filtrar hosts...**, todas as pastas com resultado abrem; abrir/fechar durante o
  filtro não altera o estado lembrado. O filtro continua batendo também no nome da função.
- Clique no host continua igual (SSH direto, ou SSH/WinBox para quem tem WinBox).

## Onde está

Só front-end: `clientes/templates/terminal.html`, bloco `HOST SIDEBAR` (`renderHosts`,
`_hostItemHtml`, `toggleHostFolder`). Os dados vêm de `listar_acessos_terminal`
(`/clientes/terminal/acessos/`), que já devolvia `funcao` (descrição).
