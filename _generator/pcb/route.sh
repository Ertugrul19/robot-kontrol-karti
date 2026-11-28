# usage: bash route.sh NAME [passes]   -> NAME.kicad_pcb (placed), NAME_r.kicad_pcb (routed), NAME_drc.txt
set -e
N=$1; P=${2:-100}
KP="/c/Program Files/KiCad/10.0/bin/python.exe"; K="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
J="/c/Users/ertug/tools/jre/jdk-25.0.4.1+1-jre/bin/java.exe"; FR="/c/Users/ertug/tools/freerouting/freerouting-2.5.0.jar"
"$KP" -u build.py $N.kicad_pcb; "$KP" -u fill.py $N.kicad_pcb
"$KP" dsn.py $N.kicad_pcb $N.dsn; python dsnpatch.py $N.dsn ${N}_p.dsn
"$J" -jar "$FR" --gui.enabled=false -de ${N}_p.dsn -do $N.ses --router.autorouter.max_passes=$P > ${N}_fr.log 2>&1 || true
"$KP" ses.py $N.kicad_pcb $N.ses ${N}_r.kicad_pcb
bash drc.sh ${N}_r.kicad_pcb > ${N}_drc.txt; head -5 ${N}_drc.txt
