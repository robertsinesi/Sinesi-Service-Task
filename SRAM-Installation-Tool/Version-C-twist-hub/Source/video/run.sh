# keeps going after a crash; finished scenes are skipped.  run.sh D|C "scenes" [WxH]
cd /home/claude/film; for i in 1 2 3 4 5 6 7 8; do RES=${3:-1920x1080} SAMPLES=4 VER=$1 python3 video.py render $2 && break; sleep 3; done
