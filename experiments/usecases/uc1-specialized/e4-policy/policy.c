/* E4 policy: eight sparse 4 KiB extents, 64 KiB apart.
 * Existing force_page_cache_ra owns EOF, allocation, and locking handling.
 * This changes policy only in the selected process; it adds no guard. */
void page_cache_sync_ra(struct readahead_control *ractl,
                       unsigned long req_count)
{
        pgoff_t index = readahead_index(ractl);
        for (unsigned int ahead = 0; ahead < 8; ahead++) {
                ractl->_index = index + ahead * 16;
                force_page_cache_ra(ractl, req_count);
        }
        ractl->_index = index;
}
