# Gurim DaVinci

Instala o DaVinci Resolve no Gurim OS e resolve o que costuma dar errado no Linux.

**O DaVinci Resolve não está neste repositório nem no pacote.** Você o baixa no site oficial da Blackmagic Design, aponta o arquivo e aceita a licença dele. DaVinci Resolve é marca da Blackmagic Design Pty. Ltd., que não tem ligação com este projeto.

![Tela inicial](capturas/1-inicio.png)

## Como usar

1. Abra o Gurim DaVinci e clique em **Abrir site oficial**. Escolha a versão para **Linux**.
2. Quando o download terminar, o aplicativo acha o arquivo em Downloads. Você também pode escolher ou arrastar o `.zip` ou `.run`.
3. Clique em **Instalar**, leia a licença da Blackmagic e digite a sua senha.

## O que ele faz

- Confere se o pacote é o de Linux e se está completo. Pacote do Windows ou download cortado é recusado com explicação.
- Instala só os componentes do sistema que faltam, sem remover nada.
- **NVIDIA:** confere o driver e instala as partes de CUDA e vídeo que faltarem.
- **AMD:** instala o ROCm, testa com a sua placa e, se não servir, troca pelo OpenCL do Mesa.
- Atualiza guardando a versão anterior e permite voltar.
- Remove o DaVinci e mantém seus projetos, LUTs, plug-ins e a licença do Studio.

## Segurança

- Nada do pacote é executado como administrador. Os arquivos são extraídos num processo sem rede, com o resto do sistema somente para leitura.
- A pasta do programa fica protegida contra escrita. O instalador original deixa tudo gravável por qualquer usuário.
- O instalador original libera teclado e mouse (`hidraw`) para qualquer programa. Aqui, só os aparelhos da Blackmagic e a chave USB do Studio são liberados, e só para quem está na sessão.
- A Blackmagic não publica o SHA-256 dos pacotes. Por isso, o aplicativo confere o formato e a integridade, mas não consegue provar a origem: baixe sempre do site oficial.

Para relatar uma falha de segurança, veja [SECURITY.md](SECURITY.md).

## O que foi testado

| Item | Situação |
|---|---|
| Instalar, atualizar, voltar e remover, em máquina virtual com o Gurim OS 0.5.6 | Testado com um pacote de teste |
| Pacote oficial 21.1 (Linux) | Formato e integridade conferidos; instalação completa em PC real ainda não testada |
| NVIDIA (CUDA) | Não testado em placa real |
| AMD | Não testado em placa real |
| DaVinci Resolve Studio, chave USB e painéis | Não testado |

## Limites do DaVinci Resolve gratuito no Linux

Ele não abre vídeos H.264 e H.265 nem som AAC. Converta antes para DNxHR ou ProRes com som PCM. São limites do programa, não do instalador.

## Gerar o pacote e testar

```bash
bash empacotar.sh
python3 -B testes/testar_motor.py
bash testes/tela.sh
```

`testes/vm.py` testa o ajudante de administrador. Rode só numa máquina virtual descartável.

## Licença

GPL-3.0 ou posterior. Veja [LICENSE](LICENSE).
