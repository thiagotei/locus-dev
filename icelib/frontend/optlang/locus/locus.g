
file_input: (_NEWLINE | maindef | codeseqdef | optseqdef | expr_stmt)*
maindef: "Main" block_cseq
codeseqdef: "CodeSeq" NAME block_cseq
optseqdef: "OptSeq" NAME block
?block_cseq: "{" stmt "}"
?block: "{" stmt "}"
//suit: simple_stmt (";" simple_stmt)

// CodeSeq rules
// Notes: 
//    - no return stmt
//
stmt_cseq: simple_stmt_cseq | compound_stmt_cseq
?simple_stmt: small_stmt_cseq (";" small_stmt_cseq)* ";" _NEWLINE
?small_stmt_cseq: (expr_stmt | flow_stmt_cseq)
?flow_stmt_cseq: break_stmt | continue_stmt

// End CodeSeq Rules

// OptSeq rules
stmt: simple_stmt | compound_stmt
?simple_stmt: small_stmt (";" small_stmt)* ";" _NEWLINE
?small_stmt: (expr_stmt | flow_stmt)

// End OptSeq Rules

expr_stmt: testlist augassign testlist -> augassign2
         | testlist ("=" testlist)+    -> assign
         | testlist

augassign: ("+=" | "-=" | "*=" | "/=" | "%=" | "&=" | "|=" | "^=" | "<<=" | ">>=" | "**=")

?flow_stmt: break_stmt | continue_stmt | return_stmt
break_stmt: "break"
continue_stmt: "continue"
return_stmt: "return" [testlist]

?compound_stmt: if_stmt | for_stmt | while_stmt | codeseqdef | optseqdef
if_stmt: "if" test block ("elif" test block)* ["else" block]
while_stmt: "while" test block
for_stmt: "for" "(" [test] ";" test ";" test ")" block

?test: or_test
?or_test: and_test ("||" and_test)*
?and_test: not_test ("&&" not_test)*
?not_test: "not" not_test | comparison
?comparison: expr (comp_op expr)*
comp_op:  ">"|"<"|"=="|">="|"<="|"!="

?expr: xor_expr ("|" xor_expr)*
?xor_expr: and_expr ("^" and_expr)*
?and_expr: shift_expr ("&" shift_expr)*
?shift_expr: arith_expr (("<<"|">>") arith_expr)*
?arith_expr: term (("+"|"-") term)*
?term: factor (("*"|"/"|"%") factor)*
?factor: ("+"|"-"|"˜~") factor | power
?power: molecule ["**" factor]
?molecule: molecule "(" [arglist] ")" -> func_call |
         | atom
?atom:  "(" test (("," test)+ [","] | ",") ")" -> tuple |
      | "[" [listmaker]  "]"
      | "{" [dictorsetmaker] "}"
      | "(" test ")"
      | NAME | number |  string+

listmaker: test ("," test )* [","]
dictorsetmaker: (test ":" test ("," test ":" test)* [","])
?testlist: test ("," test)* [","]


arglist: (argument ",")* (argument [","])

number: DEC_NUMBER | HEX_NUMBER | OCT_NUMBER | FLOAT
string: STRING | LONG_STRING

//Tokens
COMMENT: /#[^\n]*/
_NEWLINE: ( /\r?\n[\t ]*/ | COMMENT )+

%ignore /[\t \f]+/  // WS
%ignore /\\[\t \f]*\r?\n/   // LINE_CONT 
%ignore COMMENT

STRING : /[ubf]?r?("(?!"").*?(?<!\\)(\\\\)*?"|'(?!'').*?(?<!\\)(\\\\)*?')/i
LONG_STRING.2: /[ubf]?r?(""".*?(?<!\\)(\\\\)*?"""|'''.*?(?<!\\)(\\\\)*?''')/is

DEC_NUMBER: /[1-9]\d*l?/i
HEX_NUMBER: /0x[\da-f]*l?/i
OCT_NUMBER: /0o?[0-7]*l?/i
%import common.FLOAT -> FLOAT
%import common.INT -> _INT
%import common.CNAME -> NAME
