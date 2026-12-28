identification division.
program-id. COBDATFT.
data division.
linkage section.
>>source format fixed
       copy "CODATECN.cpy".
       >>source format free
procedure division using CODATECN-REC.
    evaluate true
        when CODATECN-TYPE = "1" and CODATECN-OUTTYPE = "1"
            and CODATECN-INP-DATE(5:1) not = "-"
            move CODATECN-INP-DATE(1:4) to CODATECN-0UT-DATE(1:4)
            move "-" to CODATECN-0UT-DATE(5:1) CODATECN-0UT-DATE(8:1)
            move CODATECN-INP-DATE(5:2) to CODATECN-0UT-DATE(6:2)
            move CODATECN-INP-DATE(7:2) to CODATECN-0UT-DATE(9:2)
        when CODATECN-TYPE = "2" and CODATECN-OUTTYPE = "2"
            move CODATECN-INP-DATE(1:4) to CODATECN-0UT-DATE(1:4)
            move CODATECN-INP-DATE(6:2) to CODATECN-0UT-DATE(5:2)
            move CODATECN-INP-DATE(9:2) to CODATECN-0UT-DATE(7:2)
        when other
            move "INVALID INPUT" to CODATECN-ERROR-MSG
    end-evaluate
    goback returning 0.
