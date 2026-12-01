Version 4
SymbolType CELL
RECTANGLE Normal -64 -64 64 64
LINE Normal 0 96 0 64
LINE Normal -96 -32 -64 -32
LINE Normal -96 0 -64 0
LINE Normal 0 -96 0 -64
LINE Normal 96 -32 64 -32
LINE Normal 96 32 64 32
PIN 0 96 NONE 0
PINATTR PinName ~{R}:1
PINATTR SpiceOrder 1
PIN -96 -32 NONE 0
PINATTR PinName D:2
PINATTR SpiceOrder 2
PIN -96 0 NONE 0
PINATTR PinName C:3
PINATTR SpiceOrder 3
PIN 0 -96 NONE 0
PINATTR PinName ~{S}:4
PINATTR SpiceOrder 4
PIN 96 -32 NONE 0
PINATTR PinName Q:5
PINATTR SpiceOrder 5
PIN 96 32 NONE 0
PINATTR PinName ~{Q}:6
PINATTR SpiceOrder 6
TEXT 0 51 VCenter 1 ~{R}
TEXT -10 80 VCenter 1 1
TEXT -51 -32 Left 1 D
TEXT -80 -42 Center 1 2
TEXT -51 0 Left 1 C
TEXT -80 -10 Center 1 3
TEXT 0 -51 VCenter 1 ~{S}
TEXT -10 -80 VCenter 1 4
TEXT 51 -32 Right 1 Q
TEXT 80 -42 Center 1 5
TEXT 51 32 Right 1 ~{Q}
TEXT 80 22 Center 1 6
SYMATTR Prefix X
SYMATTR InstName U
SYMATTR Value U78
