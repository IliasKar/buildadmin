#!/usr/bin/env bash
# Replaces the content of the prototype tables in the running `db` container with the CSV files
# written by `python -m buildadmin.seed`. Everything happens in one transaction: if any file is
# wrong, the tables keep their old content.
#
#   db/load_seed.sh --yes [SEED_DIR]        (SEED_DIR defaults to data/seed)
#
# --yes is required because the tables are emptied first. Use it for prototype data only.
# The CSV files are streamed into the container, so they are never mounted into it.
set -euo pipefail

seed_dir="data/seed"
confirmed=no
for arg in "$@"; do
    case "$arg" in
        --yes) confirmed=yes ;;
        -*) echo "Unknown option: $arg" >&2; exit 2 ;;
        *) seed_dir="$arg" ;;
    esac
done
if [ "$confirmed" != yes ]; then
    echo "This empties the prototype tables and loads $seed_dir. Run again with --yes to continue." >&2
    exit 2
fi

# Parents first, because of the foreign keys
tables=(admins apartments invoice_types owners tenants costs apartment_costs apartment_total_costs maintenance_companies)

for table in "${tables[@]}"; do
    [ -f "$seed_dir/$table.csv" ] || { echo "Missing $seed_dir/$table.csv (run: BUILDADMIN_DATA_DIR=./data uv run python -m buildadmin.seed)" >&2; exit 1; }
    header=$(head -n 1 "$seed_dir/$table.csv" | tr -d '\r')
    [[ "$header" =~ ^[a-z_0-9]+(,[a-z_0-9]+)*$ ]] || { echo "Unexpected header in $seed_dir/$table.csv" >&2; exit 1; }
done

printf -v table_list '%s, ' "${tables[@]}"
table_list="${table_list%, }"

{
    echo "BEGIN;"
    echo "TRUNCATE $table_list;"
    for table in "${tables[@]}"; do
        # Name the columns from the file's own header, so the order in the live table does not matter
        columns=$(head -n 1 "$seed_dir/$table.csv" | tr -d '\r')
        echo "COPY $table ($columns) FROM STDIN WITH (FORMAT csv, HEADER true);"
        cat "$seed_dir/$table.csv"
        echo '\.'
    done
    echo "COMMIT;"
} | docker compose exec -T db psql -v ON_ERROR_STOP=1 -q -U buildadmin -d buildadmin

echo "Loaded: ${tables[*]}"
