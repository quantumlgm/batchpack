Output docs/assets/demo.gif

Set Theme "Catppuccin Mocha"
Set FontSize 16
Set Width 920
Set Height 520
Set Padding 20
Set WindowBar Colorful
Set TypingSpeed 45ms

Type "source .venv/bin/activate && clear"
Enter
Sleep 500ms

Type "bp inspect ./demo_images/photo.jpg"
Enter
Sleep 2.5s

Type "bp optimize ./demo_images hard -o ./demo_out"
Enter
Sleep 3s

Type "bp convert ./demo_images/photo.jpg webp -o ./demo_out"
Enter
Sleep 2.5s
