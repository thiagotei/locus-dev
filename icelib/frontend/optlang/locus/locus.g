start: (maindef | codeseqdef | optseqdef | small_stmt)*
maindef: "Main" NAME block
codeseqdef: "CodeSeq" NAME block
optseqdef: "OptSeq" NAME block
?block: "{" subblock* "}"

subblock: stmt | "{" subblock "}" ("OR" subblock)*
stmt: simple_stmt | compound_stmt
?simple_stmt: substmt (";" substmt)* ";" | "*" optstmt
optstmt: substmt (";" substmt)* ";"
?substmt: small_stmt ("OR" small_stmt)* //["*"|"+"]
?small_stmt:  (expr_stmt | flow_stmt)

expr_stmt: testlist augassign testlist -> augassign2
         | testlist ("=" testlist)+    -> assign
         | testlist

augassign: ("+=" | "-=" | "*=" | "/=" | "%=" | "&=" | "|=" | "^=" | "<<=" | ">>=" | "**=")

?flow_stmt: break_stmt | continue_stmt | return_stmt
break_stmt: "break"
continue_stmt: "continue"
return_stmt: "return" [testlist]

?compound_stmt: if_stmt | for_stmt | while_stmt 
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
?factor: ("+"|"-"|"~") factor | power
?power: molecule ["**" factor]
?molecule: molecule "(" [arglist] ")" -> opt_call
         | molecule "." NAME -> getattr
         | atom
?atom: "(" test (("," test)+ [","] | ",") ")" -> tuple
      | "[" [listmaker]  "]"
      | "{" [dictorsetmaker] "}"
      | "(" test ")"
      | NAME | number |  string+

listmaker: test ("," test )* [","]
dictorsetmaker: (test ":" test ("," test ":" test)* [","])
?testlist: test ("," test)* [","]

arglist: (argument ",")* (argument [","])
argument: test | test "=" test

number: DEC_NUMBER | HEX_NUMBER | OCT_NUMBER | FLOAT
string: ESCAPED_STRING

DEC_NUMBER: /[1-9]\d*l?/i
HEX_NUMBER: /0x[\da-f]*l?/i
OCT_NUMBER: /0o?[0-7]*l?/i
COMMENT: /#[^\n]*/

%import common.ESCAPED_STRING
%import common.FLOAT -> FLOAT
%import common.INT -> _INT
%import common.WORD
%import common.CNAME -> NAME
%import common.NEWLINE
%ignore /[\t \f]+/  // WS
%ignore NEWLINE
%ignore COMMENT
