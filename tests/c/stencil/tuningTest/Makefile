ALL: all-redirect

# Change these to match your compilers
#CC = clang
CC = gcc
# Make sure you use optimization - it can make a big business
#CFLAGS = -O0 -g -DPRINT_OUT # -fopenmp
CFLAGS = -Wall -O3 # -fopenmp

EXECS = sten3d

all-redirect: $(EXECS)

sten3d: stencil3d.o  mysecond.o main.o dummy.o
	$(CC) -o $@ $(CFLAGS) $^ 

.c.o:
	$(CC) -c $(CFLAGS) $<
.f.o:
	$(FC) -c $(FCFLAGS) $<

clean:
	rm -f *.o

realclean: clean
	rm -f $(EXECS)

.PHONY: clean realclean all-redirect
