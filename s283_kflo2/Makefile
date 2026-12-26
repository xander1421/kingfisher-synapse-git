CC      ?= gcc
NVCC    ?= nvcc
CFLAGS  := -O2 -std=c11 -Wall -Wextra

all: kflo2_cpu kflo2_cuda

kflo2_cpu: kflo2_cpu.c kflo2_common.h
	$(CC) $(CFLAGS) -o $@ kflo2_cpu.c

kflo2_cuda: kflo2_cuda.cu kflo2_common.h
	$(NVCC) -O2 -o $@ kflo2_cuda.cu

clean:
	rm -f kflo2_cpu kflo2_cuda
