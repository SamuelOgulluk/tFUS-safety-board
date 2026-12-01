* Reduced-order ADL5511 filter coherence test - NOT a manufacturer macromodel.
* Physical J1 coupling/load + independent FLT1/2/3 response + ideal square/RC/sqrt.
* FLT1/2/3 are NOT asserted to form the real internal RMS algorithm.
.param FREQ=517k VINC_RMS=.3 T0=100u WIDTH=50u PHASE=0 CSCALE=1 MAXSTEP=10n PERIOD=1000000.0u
.param VPK={sqrt(2)*VINC_RMS}
Bgate gate 0 V=if(time<T0,0,if(mod(time-T0,PERIOD)<WIDTH,1,0))
Bsrc src 0 V=2*VPK*sin(2*pi*FREQ*(time-T0)+PHASE*pi/180)*V(gate)
Rsource src j1 50
R6 j1 0 75
C18 j1 rfin 100n
R_ADL_INPUT rfin 0 250
C40 j1 fast_top 100n
R11 fast_top fast_mid 8.87k
R12 fast_mid 0 2.2k
* FLT1 monitor only: low-pass input/reference branch, no invented RMS feedback.
B_sense sense_rf 0 V=V(rfin)
R_FLT1 sense_rf flt1 10k
C_FLT1 flt1 0 {1.005n*CSCALE}
* RMS reference: first-order filtering of instantaneous square, then square root.
Bsq squared 0 V=V(rfin)*V(rfin)
R_FLT4 squared ms 400
C_FLT4 ms 0 {22.02n*CSCALE}
Brms rms_eq 0 V=sqrt(max(V(ms),0))
* Nominal output mapping is illustrative, NOT a calibrated 517 kHz gain/offset.
Braw vrms_raw 0 V=1.9*V(rms_eq)+.023
Rout vrms_raw vrms_out 100
Rsh vrms_out 0 10k
* Installed RMS measurement divider/buffer/ADC RC.
R1 vrms_out analog1 10k
R8 analog1 0 20k
C3 analog1 0 100p
Bbuffer buf 0 V=V(analog1)
R40 buf adc_ch0 100
C66 adc_ch0 0 1n
* Diagnostic envelope branch; not cascaded into ideal RMS estimator.
Babs abs_rf 0 V=abs(V(rfin))
R_FLT2 abs_rf flt2 400
C_FLT2 flt2 0 {4.7004n*CSCALE}
R_FLT3 flt2 flt3 250
C_FLT3 flt3 0 {8.2008n*CSCALE}
.options plotwinsize=0 reltol=.0001 abstol=1n numdgt=10
.tran 0 {T0+WIDTH+300u} 0 {MAXSTEP}
.save V(gate) V(j1) V(rfin) V(rms_eq) V(ms) V(vrms_out) V(adc_ch0) V(flt1) V(flt2) V(flt3)
