# the finite-element runs of 24 December: ./fe_runs.sh (about 45 minutes on two cores)
export MKL_NUM_THREADS=2
f(){ ./r.sh "" 1 $1 $2; }
export HMIN=.15 RB=2 HS=.25 CUT=1; f hook; HS=.35 f latch; export CUT=
export HMIN=.35 RB=2.5 HS=.5; f frontbar; f backbar; HS=.35 f foot
export PLAIN=1; HMIN=.35 RB=2 HS=.5; f body; for c in in out open side; do LC=$c f body; done
export HMIN=.3 RB=1.2 HS=.3
export RB=1.5; MU=.35 f jaw use; MU=.15 f jaw use; MU=.15 LC=jam f jaw use; MU=.35 LC=jam f jaw use
export PLAIN=1 HMIN=.3 RB=1.2 HS=.3
MU=.15 f lever use; MU=.35 LC=jam f lever use; MU=.15 LC=jam f lever use
for c in in out; do MU=.35 LC=$c f lever use; done
REST=1 MU=.35 LC=side f lever use; MU=.35 f lever use; MU=.35 LC=open f lever use
