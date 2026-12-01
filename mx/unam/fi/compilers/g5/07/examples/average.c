int count = 4;

float average(float total, int n) {
    return total / n;
}

int main() {
    int i = 1;
    int total = 0;
    while (i <= count) {
        total = total + i;
        i = i + 1;
    }
    float result = average(total, count);
    if (result > 2)
        return total;
    else
        return 0;
}
