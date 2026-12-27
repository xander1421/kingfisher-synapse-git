CC        ?= gcc
NVCC      ?= nvcc
CUDA_ARCH ?= sm_89
CFLAGS    := -O2 -std=c11 -Wall -Wextra

all: kflo2_cpu kflo2_cuda

kflo2_cpu: kflo2_cpu.c kflo2_common.h
	$(CC) $(CFLAGS) -o $@ kflo2_cpu.c

kflo2_cuda: kflo2_cuda.cu kflo2_common.h
	$(NVCC) -O2 -arch=$(CUDA_ARCH) -o $@ kflo2_cuda.cu

clean:
	rm -f kflo2_cpu kflo2_cuda
