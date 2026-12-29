# CannonBall 0.2.0 para Chimera 414da0c9

## Como usar

Crie um projeto, selecione CannonBall e carregue um único ZIP de OutRun Revision B de até 64 MiB. As ROMs são identificadas por tamanho e CRC32, inclusive em subpastas. Para usar as pistas japonesas, inclua também as ROMs japonesas no mesmo ZIP.

Pressione C para inserir uma ficha e Enter para iniciar ou confirmar a música. As setas controlam a direção. Use Z para acelerar, X para frear, A para marcha baixa, S para marcha alta e V para mudar a câmera.

Os 23 ajustes ficam na criação do projeto. Play Game usa a configuração escolhida. Original e Enhanced aplicam predefinições próprias. Continuous percorre o trajeto contínuo. Time Trial abre o mapa de seleção de pista. O Chimera controla a janela e a tela cheia.

## Compilação no Windows

O arquivo CannonBall-0.2.0-source.zip da release contém o código do core e das dependências usadas. Extraia o arquivo preservando as pastas irmãs chimera-core-cannonball e Builds. Instale o Python 3.11 ou posterior e coloque o Zig 0.13.0 em Builds/cc/ziglang/zig.exe com a respectiva pasta lib.

A partir da pasta chimera-core-cannonball, execute `python build.py`. O pacote ficará em `build/cannonball.chimeraCore`. Use uma pasta build vazia ao trocar dependências, cabeçalhos ou flags de compilação.

- Builds/cannon-src contém o [CannonBall do Libretro](https://github.com/libretro/cannonball/tree/2e3aa8b7cc447e803be93b2222eacdfacd4e5ddc).
- Builds/psych-kit contém os componentes usados do [miniBox](https://github.com/ToolAssisted-run/chimera-common-minibox/tree/d675069680e060c1307453bc2833b99f3006594e).
- Builds/miniz.zip contém miniz.c, miniz.h e a licença.

## Testes

Ajuste o caminho de chimera-run.exe nos testes para a instalação 414da0c9. Use um conjunto completo com as ROMs japonesas.

```powershell
python test.py "C:\Jogos\OutRun\roms.zip"
python check_options.py "C:\Jogos\OutRun\roms.zip"
```

O primeiro teste verifica o ZIP completo, um conjunto mínimo com arquivos renomeados e erros de ROM ausente. O segundo verifica modos, resoluções, taxas de quadros, duração do áudio e retomada de estado a 120 Hz.

Consulte LICENSE.txt para as condições de uso e redistribuição do CannonBall. As ROMs não acompanham o core.
