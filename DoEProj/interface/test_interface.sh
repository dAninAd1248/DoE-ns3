#!/bin/bash

API_BASE_URL="${DOE_API_BASE_URL:-http://127.0.0.1:8000}"
LAST_TEST_ID=""

api_require_dependencies() {
    if ! command -v curl >/dev/null 2>&1 || ! command -v jq >/dev/null 2>&1; then
        whiptail --title "API Error" --msgbox \
            "This interface requires both curl and jq to call the backend." 8 78
        return 1
    fi
}

api_create_test() {
    local name="$1"
    local latency_ms="$2"
    local bandwidth_mbps="$3"
    local packet_loss_percent="$4"
    local jitter_ms="$5"
    local attack="$6"

    curl --fail-with-body --silent --show-error \
        --request POST "$API_BASE_URL/api/v1/tests" \
        --header "Content-Type: application/json" \
        --data "$(jq -n \
            --arg name "$name" \
            --arg attack "$attack" \
            --argjson latency "$latency_ms" \
            --argjson bandwidth "$bandwidth_mbps" \
            --argjson packet_loss "$packet_loss_percent" \
            --argjson jitter "$jitter_ms" \
            '{
                name: $name,
                description: "Created from the DoE testbed interface",
                configuration: {
                    network: {
                        latency_ms: $latency,
                        jitter_ms: $jitter,
                        packet_loss_percent: $packet_loss,
                        bandwidth_mbps: $bandwidth
                    },
                    applications: {
                        cyber_attack: $attack
                    }
                }
            }')"
}

api_start_test() {
    local test_id="$1"

    curl --fail-with-body --silent --show-error \
        --request POST "$API_BASE_URL/api/v1/tests/$test_id/start"
}

api_get_test() {
    local test_id="$1"

    curl --fail-with-body --silent --show-error \
        --request GET "$API_BASE_URL/api/v1/tests/$test_id"
}

api_list_tests() {
    curl --fail-with-body --silent --show-error \
        --request GET "$API_BASE_URL/api/v1/tests"
}

api_get_test_logs() {
    local test_id="$1"

    curl --fail-with-body --silent --show-error \
        --request GET "$API_BASE_URL/api/v1/tests/$test_id/logs"
}

run_backend_test() {
    local testbed="$1"
    local latency_ms="$2"
    local bandwidth_mbps="$3"
    local packet_loss_percent="$4"
    local jitter_ms="$5"
    local attack="$6"
    local create_response
    local start_response
    local status_response
    local test_status

    api_require_dependencies || return 1

    create_response=$(api_create_test \
        "$testbed Test" \
        "$latency_ms" \
        "$bandwidth_mbps" \
        "$packet_loss_percent" \
        "$jitter_ms" \
        "$attack") || return 1

    LAST_TEST_ID=$(printf '%s' "$create_response" | jq -r '.id // empty')
    if [ -z "$LAST_TEST_ID" ]; then
        return 1
    fi

    start_response=$(api_start_test "$LAST_TEST_ID") || return 1
    test_status=$(printf '%s' "$start_response" | jq -r '.status // "UNKNOWN"')

    status_response=$(api_get_test "$LAST_TEST_ID") || return 1
    test_status=$(printf '%s' "$status_response" | jq -r '.status // "UNKNOWN"')

    whiptail --title "Run Custom Test" --msgbox \
        "$testbed test submitted.\nTest ID: $LAST_TEST_ID\nStatus: $test_status" 10 78
}

select_test_for_logs() {
    local tests_response
    local test_count
    local test_id
    local test_name
    local test_status
    local selection
    local -a test_options=()

    api_require_dependencies || return 1
    tests_response=$(api_list_tests) || {
        whiptail --title "API Error" --msgbox \
            "The available tests could not be retrieved." 8 78
        return 1
    }

    test_count=$(printf '%s' "$tests_response" | jq -r '.tests | length')
    if [ "$test_count" -eq 0 ]; then
        whiptail --title "Viewing Output / Logs" --msgbox \
            "No tests are available." 8 78
        return 1
    fi

    while IFS=$'\t' read -r test_id test_name test_status; do
        test_options+=("$test_id" "$test_name [$test_status]")
    done < <(printf '%s' "$tests_response" | jq -r '
        .tests[] | [.id, .name, .status] | @tsv')

    selection=$(whiptail --title "Select Test Logs" \
        --menu "Choose a test to view its logs:" 20 100 10 \
        "${test_options[@]}" 3>&1 1>&2 2>&3)
    if [ $? -ne 0 ] || [ -z "$selection" ]; then
        return 1
    fi

    LAST_TEST_ID="$selection"
}

# show_last_test_logs() {
#     local logs_response
#     local logs

#     select_test_for_logs || return
#     logs_response=$(api_get_test_logs "$LAST_TEST_ID") || {
#         whiptail --title "API Error" --msgbox \
#             "The backend logs could not be retrieved." 8 78
#         return
#     }

#     logs=$(printf '%s' "$logs_response" | jq -r '
#         if (.logs | length) == 0 then
#             "No logs available."
#         else
#             .logs[] | "\(.timestamp): \(.message)"
#         end')
#     whiptail --title "Test Logs - $LAST_TEST_ID" --msgbox "$logs" 15 100
# }


show_last_test_logs() {
    local logs_response
    local logs
    local temp_file

    select_test_for_logs || return

    logs_response=$(api_get_test_logs "$LAST_TEST_ID") || {
        whiptail --title "API Error" --msgbox \
            "The backend logs could not be retrieved." 8 78
        return
    }

    logs=$(printf '%s' "$logs_response" | jq -r '
        if (.logs | length) == 0 then
            "No logs available."
        else
            .logs[] | "\(.timestamp)\n\(.message)\n"
        end')

    temp_file=$(mktemp) || return 1

    printf '%s\n' "$logs" > "$temp_file"

    whiptail --title "Test Report - $LAST_TEST_ID" \
        --scrolltext --textbox "$temp_file" 25 100

    rm -f "$temp_file"
}


# ==========================================
# INITIAL USER AUTHENTICATION & GREETING
# ==========================================
whiptail --title "Hello curious user!" --msgbox "Welcome to the DoE Project Testbed beta interface!" 8 78

username=$(whiptail --inputbox "Please enter your name:" 8 78 --title "User" 3>&1 1>&2 2>&3)
whiptail --title "Hello!" --msgbox "Nice to meet you, $username!" 8 78

password=$(whiptail --passwordbox "Lend your credentials here to verify authentication:" 8 78 --title "Password" 3>&1 1>&2 2>&3)
whiptail --title "Verification Successful" --msgbox "Authentication successful! Hello, $username!" 8 78

# ==========================================
# MAIN TESTBED SELECTION MENU
# ==========================================
while true; do
    which_area=$(whiptail --title "DoE Project Testbed - $username" --menu "What would you want to do, $username?" 16 78 4 \
        "1" "Run Tests" \
        "2" "View Output / Logs" \
        "3" "Exit" 3>&1 1>&2 2>&3)

    # Break loop if user presses ESC or Cancel
    if [ $? -ne 0 ]; then
        break
    fi

    case $which_area in
        "1")
            # --------------------------------------
            # 1. RUN TESTS
            # --------------------------------------
            while true; do
                choice=$(whiptail --title "Run Tests" --menu "What would you want to run tests on?" 16 78 4 \
                    "1" "Digital Twin Testbed" \
                    "2" "Microgrid Testbed" \
                    "3" "Back to Main Menu" 3>&1 1>&2 2>&3)

                if [ $? -ne 0 ]; then
                    break
                fi

                case $choice in
                    #--------------------------------------
                    # DIGITAL TWIN SIMULATIONS
                    #--------------------------------------
                    "1")
                        while true; do
                            sub_choice=$(whiptail --title "Digital Twin Simulations" --menu "Please choose a simulation to run:" 15 78 3 \
                                "1" "Run Custom Test" \
                                "2" "View Output / Logs" \
                                "3" "Back" 3>&1 1>&2 2>&3)

                            if [ $? -ne 0 ]; then
                                break
                            fi

                            case $sub_choice in
                                "1")
                                    latency=$(whiptail --title "Run Custom Test" --inputbox "Latency (ms):" 8 78 3>&1 1>&2 2>&3)
                                    bandwidth=$(whiptail --title "Run Custom Test" --inputbox "Bandwidth (Mbps):" 8 78 3>&1 1>&2 2>&3)
                                    packet_loss=$(whiptail --title "Run Custom Test" --inputbox "Packet Loss (%):" 8 78 3>&1 1>&2 2>&3)
                                    jitter=$(whiptail --title "Run Custom Test" --inputbox "Jitter (ms):" 8 78 3>&1 1>&2 2>&3)

                                    cyber_attack="No Attack"
                                    run_backend_test "Digital Twin" "$latency" "$bandwidth" \
                                        "$packet_loss" "$jitter" "$cyber_attack" ||
                                        whiptail --title "API Error" --msgbox \
                                            "The backend test could not be created or started." 8 78
                                    ;;
                                "2")
                                    {
                                        show_last_test_logs


                                    }
                                    
                                    ;;
                                "3")
                                    break
                                    ;;
                            esac
                        done
                        ;;
                    "2")

                        #--------------------------------------
                        # MICROGRID SIMULATIONS
                        #--------------------------------------
                        while true; do
                            sub_choice=$(whiptail --title "Microgrid Testbed" --menu "Please choose an option:" 15 78 3 \
                                "1" "Run Custom Test" \
                                "2" "View Output / Logs" \
                                "3" "Back" 3>&1 1>&2 2>&3)

                            if [ $? -ne 0 ]; then
                                break
                            fi

                            case $sub_choice in
                                "1")
                                    latency=$(whiptail --title "Run Custom Test" --inputbox "Latency (ms):" 8 78 3>&1 1>&2 2>&3)
                                    bandwidth=$(whiptail --title "Run Custom Test" --inputbox "Bandwidth (Mbps):" 8 78 3>&1 1>&2 2>&3)
                                    packet_loss=$(whiptail --title "Run Custom Test" --inputbox "Packet Loss (%):" 8 78 3>&1 1>&2 2>&3)
                                    jitter=$(whiptail --title "Run Custom Test" --inputbox "Jitter (ms):" 8 78 3>&1 1>&2 2>&3)

                                    cyber_attack="No Attack"
                                    run_backend_test "Microgrid" "$latency" "$bandwidth" \
                                        "$packet_loss" "$jitter" "$cyber_attack" ||
                                        whiptail --title "API Error" --msgbox \
                                            "The backend test could not be created or started." 8 78
                                    ;;
                                "2")
                                    show_last_test_logs
                                    ;;
                                "3")
                                    break
                                    ;;
                            esac
                        done
                        ;;
                    "3")
                        break
                        ;;
                    "4")
                        break
                        ;;
                esac
            done
            ;;

        "2")
            # --------------------------------------
            # 2. VIEW OUTPUT / LOGS
            # --------------------------------------
            while true; do
                choice=$(whiptail --title "Choose device" --menu "Welcome, $username! Please choose which device to view outputs/logs for:" 16 78 4 \
                    "1" "Digital Twin Testbed" \
                    "2" "Microgrid Testbed" \
                    "3" "Back to Main Menu" 3>&1 1>&2 2>&3)

                if [ $? -ne 0 ]; then
                    break
                fi

                case $choice in
                    "1")
                         show_last_test_logs

                            # This feature is under development
                            ;;
                    "2")
                        show_last_test_logs

                            # This feature is under development
                            ;;
                    "3")
                        break
                        ;;
                esac
            done
            ;;

        "3")
            # --------------------------------------
            # 3. EXIT SCRIPT
            # --------------------------------------
            whiptail --title "Exit" --msgbox "Awe.. Hate to see you go, $username... Goodbye!" 8 78
            break
            ;;
    esac
done

echo "Exiting DoE Project Testbed script..."