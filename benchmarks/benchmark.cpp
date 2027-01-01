
#include <iostream>

__declspec(noinline)
long long calculate(long long limit) {
    long long i = 0;
    long long sum = 0;

    while (i < limit) {
        sum += i;
        i++;
    }

    return sum;
}

int main() {
    std::cout << calculate(10000000LL) << '\n';
    return 0;
}
