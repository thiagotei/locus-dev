ALL: all-redirect

# Change these to match your compilers
#CC = clang
#CC = gcc
FC = gfortran

# Make sure you use optimization - it can make a big business
CFLAGS = -Wall -O2
FFLAGS = -Wall -O2

EXECS = mm mm_thiago

all-redirect: $(EXECS)

mm: mm.o dummyf.o mysecond.o
	$(FC) -o $@ $(FFLAGS) $^ 

mm_thiago: mm_thiago.o dummyf.o mysecond.o
	$(FC) -o $@ $(FFLAGS) $^ 

mmc: mmc.o dummy.o mysecond.o
	$(CC) -o $@ $(CFLAGS) $^ 

.c.o:
	$(CC) -c $(CFLAGS) $<
.f.o:
	$(FC) -c $(FCFLAGS) $<
#.f90.o:
%.o: %.f90
	$(FC) -c $(FCFLAGS) $<
clean:
	rm -f *.o

realclean: clean
	rm -f $(EXECS)

.PHONY: clean realclean all-redirect
