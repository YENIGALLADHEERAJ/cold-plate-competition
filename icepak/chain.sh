cd "D:/Cold Plate Competition/icepak"
py batch.py jobs_tol.txt > batch_tol.out 2>&1
taskkill //F //IM ansysedtsv.exe > /dev/null 2>&1
C=0.46667-0.1-15.1-25.0
py export_archives.py st2_x7.07_none_d0 st2_x7.07_${C}_d0 st2_x-3.75_none_d0 st2_x-3.75_${C}_d0 > export.out 2>&1
taskkill //F //IM ansysedtsv.exe > /dev/null 2>&1
echo CHAIN_DONE
