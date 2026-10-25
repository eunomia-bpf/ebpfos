/* Linux lib/random32.c test1 and first four test2 (GSL taus113) vectors. */
struct prandom_vector { unsigned seed, iteration, expected; };
static const struct prandom_vector prandom_vectors[] = {
 {1U,1U,3484351685U}, {2U,1U,2623130059U},
 {3U,1U,3125133893U}, {4U,1U,984847254U},
 {931557656U,959U,2975593782U}, {1339693295U,876U,3887776532U},
 {1545556285U,961U,1615538833U}, {601730776U,723U,1776162651U}
};
